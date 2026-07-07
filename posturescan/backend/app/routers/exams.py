"""Endpoints de exames: criação, upload de fotos por vista, análise e relatório."""
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import (
    ALLOWED_EXTENSIONS, ANNOTATED_DIR, EXAM_GUIDELINES, MAX_UPLOAD_MB,
    REPORTS_DIR, UPLOADS_DIR, VIEW_LABELS, VIEWS,
)
from ..database import get_db
from ..services import annotation, pdf_report, posture_analysis
from ..services.pose_detection import PoseDetectionError, detect_landmarks

router = APIRouter(prefix="/api/exams", tags=["exames"])


def _exam_or_404(exam_id: int, db: Session) -> models.Exam:
    exam = db.get(models.Exam, exam_id)
    if not exam:
        raise HTTPException(404, "Exame não encontrado.")
    return exam


def _photo_out(photo: models.Photo) -> dict:
    return {
        "id": photo.id,
        "view": photo.view,
        "file_path": f"/files/uploads/{Path(photo.file_path).name}",
        "annotated_path": f"/files/annotated/{Path(photo.annotated_path).name}" if photo.annotated_path else None,
        "error": photo.error,
        "metrics": json.loads(photo.metrics_json) if photo.metrics_json else None,
    }


def _exam_out(exam: models.Exam) -> dict:
    return {
        "id": exam.id,
        "patient_id": exam.patient_id,
        "status": exam.status,
        "clinical_notes": exam.clinical_notes,
        "report_path": f"/api/exams/{exam.id}/report" if exam.report_path else None,
        "created_at": exam.created_at.isoformat(),
        "analyzed_at": exam.analyzed_at.isoformat() if exam.analyzed_at else None,
        "patient": schemas.PatientOut.model_validate(exam.patient).model_dump(),
        "photos": [_photo_out(p) for p in exam.photos],
    }


@router.get("/guidelines", response_model=schemas.GuidelinesOut)
def get_guidelines():
    """Orientações de padronização do exame para exibição no frontend."""
    return {"guidelines": EXAM_GUIDELINES, "views": list(VIEWS), "view_labels": VIEW_LABELS}


@router.post("", status_code=201)
def create_exam(payload: schemas.ExamCreate, db: Session = Depends(get_db)):
    if not db.get(models.Patient, payload.patient_id):
        raise HTTPException(404, "Paciente não encontrado.")
    exam = models.Exam(patient_id=payload.patient_id, clinical_notes=payload.clinical_notes)
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return _exam_out(exam)


@router.get("")
def list_exams(db: Session = Depends(get_db)):
    exams = db.scalars(select(models.Exam).order_by(models.Exam.created_at.desc())).all()
    return [_exam_out(e) for e in exams]


@router.get("/{exam_id}")
def get_exam(exam_id: int, db: Session = Depends(get_db)):
    return _exam_out(_exam_or_404(exam_id, db))


@router.post("/{exam_id}/photos/{view}", status_code=201)
def upload_photo(exam_id: int, view: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Recebe a foto de uma vista. Substitui a foto anterior da mesma vista, se existir."""
    exam = _exam_or_404(exam_id, db)
    if view not in VIEWS:
        raise HTTPException(422, f"Vista inválida. Use uma de: {', '.join(VIEWS)}")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(422, f"Formato não suportado. Use: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    dest = UPLOADS_DIR / f"exam{exam.id}_{view}_{uuid.uuid4().hex[:8]}{ext}"
    size = 0
    with dest.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_UPLOAD_MB * 1024 * 1024:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"Arquivo excede o limite de {MAX_UPLOAD_MB} MB.")
            out.write(chunk)

    # Substitui foto existente da mesma vista
    existing = db.scalars(
        select(models.Photo).where(models.Photo.exam_id == exam.id, models.Photo.view == view)
    ).first()
    if existing:
        Path(existing.file_path).unlink(missing_ok=True)
        if existing.annotated_path:
            Path(existing.annotated_path).unlink(missing_ok=True)
        db.delete(existing)
        db.flush()

    photo = models.Photo(exam_id=exam.id, view=view, file_path=str(dest))
    exam.status = "pendente"
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return _photo_out(photo)


@router.post("/{exam_id}/analyze")
def analyze_exam(exam_id: int, db: Session = Depends(get_db)):
    """Roda a detecção de landmarks, métricas e anotação para todas as fotos do exame."""
    exam = _exam_or_404(exam_id, db)
    if not exam.photos:
        raise HTTPException(422, "Envie ao menos uma foto antes de analisar.")

    any_ok = False
    for photo in exam.photos:
        photo.error = None
        try:
            landmarks, _size = detect_landmarks(photo.file_path)
            result = posture_analysis.analyze_view(photo.view, landmarks)

            annotated = ANNOTATED_DIR / f"{Path(photo.file_path).stem}_anotada.jpg"
            annotation.annotate_image(photo.file_path, landmarks, photo.view, str(annotated))

            photo.landmarks_json = json.dumps({str(k): v.as_dict() for k, v in landmarks.items()})
            photo.metrics_json = json.dumps(result, ensure_ascii=False)
            photo.annotated_path = str(annotated)
            any_ok = True
        except PoseDetectionError as exc:
            photo.error = str(exc)
        except Exception as exc:  # noqa: BLE001 — erro isolado por foto não derruba o exame
            photo.error = f"Erro inesperado na análise: {exc}"

    exam.status = "analisado" if any_ok else "erro"
    exam.analyzed_at = datetime.now(timezone.utc)
    exam.report_path = None  # relatório antigo fica desatualizado
    db.commit()
    db.refresh(exam)
    return _exam_out(exam)


@router.get("/{exam_id}/report")
def get_report(exam_id: int, db: Session = Depends(get_db)):
    """Gera (se necessário) e baixa o relatório PDF do exame."""
    exam = _exam_or_404(exam_id, db)
    if exam.status != "analisado":
        raise HTTPException(422, "O exame precisa ser analisado antes de gerar o relatório.")

    if not exam.report_path or not Path(exam.report_path).exists():
        out = REPORTS_DIR / f"exame_{exam.id}_relatorio.pdf"
        pdf_report.generate_report(exam, str(out))
        exam.report_path = str(out)
        db.commit()

    return FileResponse(
        exam.report_path,
        media_type="application/pdf",
        filename=f"posturescan_exame_{exam.id}.pdf",
    )


@router.delete("/{exam_id}", status_code=204)
def delete_exam(exam_id: int, db: Session = Depends(get_db)):
    exam = _exam_or_404(exam_id, db)
    for photo in exam.photos:
        Path(photo.file_path).unlink(missing_ok=True)
        if photo.annotated_path:
            Path(photo.annotated_path).unlink(missing_ok=True)
    if exam.report_path:
        Path(exam.report_path).unlink(missing_ok=True)
    db.delete(exam)
    db.commit()
