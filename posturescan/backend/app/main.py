"""PostureScan AI — API FastAPI.

Módulo do RunMotion AI para análise postural fotogramétrica:
upload de fotos por vista, detecção de landmarks (MediaPipe Pose),
cálculo de assimetrias, imagem anotada e relatório em PDF.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import ANNOTATED_DIR, STORAGE_DIR, UPLOADS_DIR
from .database import Base, engine
from .routers import exams, patients

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="PostureScan AI",
    description=(
        "Análise postural a partir de fotos (vistas anterior, posterior e laterais). "
        "As medidas são estimativas por imagem 2D e não constituem diagnóstico médico."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients.router)
app.include_router(exams.router)

# Servir fotos originais e anotadas para o frontend e o PDF
app.mount("/files", StaticFiles(directory=str(STORAGE_DIR)), name="files")


@app.get("/api/health")
def health():
    return {"status": "ok", "module": "PostureScan AI"}
