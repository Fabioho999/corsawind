"""Geração do relatório postural em PDF (ReportLab).

Estrutura do relatório:
- cabeçalho e dados do paciente;
- orientações de padronização usadas no exame;
- por vista: foto original, imagem anotada e tabela de achados;
- observações clínicas registradas;
- limitações da análise e aviso legal.
"""
import json
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from ..config import EXAM_GUIDELINES, VIEW_LABELS

ACCENT = colors.HexColor("#1f5fa8")
LIGHT = colors.HexColor("#eef3f9")

LIMITATIONS = [
    "As medidas são estimadas a partir de imagens 2D e dependem diretamente do "
    "posicionamento da câmera, da iluminação e da postura momentânea do paciente.",
    "Pequenas rotações do corpo em relação à câmera podem alterar os ângulos medidos.",
    "A detecção automática de pontos anatômicos possui margem de erro, especialmente "
    "com roupas largas, cabelos soltos ou fundo não uniforme.",
    "A inclinação pélvica é uma estimativa indireta; a avaliação real exige palpação "
    "de referências ósseas.",
    "Os valores de referência utilizados são aproximados e não validados clinicamente "
    "para fins diagnósticos.",
]

DISCLAIMER = (
    "Este relatório NÃO constitui diagnóstico médico. Os achados descritos são "
    "aproximações visuais geradas por software a partir de fotografias e necessitam "
    "correlação com avaliação física presencial realizada por profissional de saúde "
    "habilitado. Este documento não substitui consulta, exame clínico ou exames de imagem."
)


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("PSTitle", parent=ss["Title"], fontSize=20, textColor=ACCENT, spaceAfter=2))
    ss.add(ParagraphStyle("PSHeading", parent=ss["Heading2"], textColor=ACCENT, spaceBefore=14, spaceAfter=6))
    ss.add(ParagraphStyle("PSBody", parent=ss["BodyText"], fontSize=9.5, leading=13))
    ss.add(ParagraphStyle("PSSmall", parent=ss["BodyText"], fontSize=8, leading=11, textColor=colors.HexColor("#555555")))
    ss.add(ParagraphStyle("PSWarn", parent=ss["BodyText"], fontSize=9, leading=12.5,
                          textColor=colors.HexColor("#8a2a0f"), backColor=colors.HexColor("#fdf0ec"),
                          borderPadding=8, borderColor=colors.HexColor("#e0b5a8"), borderWidth=1))
    return ss


def _scaled_image(path: str, max_w: float, max_h: float) -> Image | None:
    p = Path(path)
    if not p.exists():
        return None
    iw, ih = ImageReader(str(p)).getSize()
    ratio = min(max_w / iw, max_h / ih)
    return Image(str(p), width=iw * ratio, height=ih * ratio)


def _metrics_table(metrics: list[dict], styles) -> Table:
    header = [Paragraph(f"<b>{h}</b>", styles["PSBody"]) for h in ("Métrica", "Valor", "Classificação", "Observação")]
    rows = [header]
    for m in metrics:
        rows.append([
            Paragraph(m["name"], styles["PSBody"]),
            Paragraph(f"{m['value']}{m['unit']}", styles["PSBody"]),
            Paragraph(m["classification"], styles["PSBody"]),
            Paragraph(m["description"], styles["PSSmall"]),
        ])
    table = Table(rows, colWidths=[4.6 * cm, 1.7 * cm, 4.2 * cm, 6.5 * cm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def generate_report(exam, out_path: str) -> str:
    """Monta o PDF do exame e retorna o caminho gerado."""
    styles = _styles()
    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.4 * cm,
        title=f"PostureScan AI - Relatorio exame {exam.id}",
    )
    story = []

    # Cabeçalho
    story.append(Paragraph("PostureScan AI — Relatório de Análise Postural", styles["PSTitle"]))
    story.append(Paragraph("Módulo do RunMotion AI · Análise fotogramétrica assistida por computador", styles["PSSmall"]))
    story.append(Spacer(1, 10))

    # Dados do paciente
    patient = exam.patient
    story.append(Paragraph("Dados do paciente", styles["PSHeading"]))
    info = [
        ["Nome", patient.name, "Exame nº", str(exam.id)],
        ["Data de nascimento", patient.birth_date or "—", "Data do exame",
         exam.created_at.strftime("%d/%m/%Y %H:%M")],
        ["Sexo", patient.sex or "—", "Emitido em", datetime.now().strftime("%d/%m/%Y %H:%M")],
    ]
    t = Table(info, colWidths=[3.4 * cm, 5.5 * cm, 3.4 * cm, 4.7 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e4")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

    # Padronização do exame
    story.append(Paragraph("Padronização utilizada na captura", styles["PSHeading"]))
    for g in EXAM_GUIDELINES:
        story.append(Paragraph(f"• {g}", styles["PSSmall"]))

    # Resultados por vista
    order = ("anterior", "posterior", "lateral_direita", "lateral_esquerda")
    photos = sorted(exam.photos, key=lambda p: order.index(p.view) if p.view in order else 99)
    for photo in photos:
        story.append(PageBreak())
        story.append(Paragraph(VIEW_LABELS.get(photo.view, photo.view), styles["PSHeading"]))

        original = _scaled_image(photo.file_path, 8.2 * cm, 11 * cm)
        annotated = _scaled_image(photo.annotated_path, 8.2 * cm, 11 * cm) if photo.annotated_path else None
        if original and annotated:
            pair = Table(
                [[original, annotated],
                 [Paragraph("Foto analisada", styles["PSSmall"]), Paragraph("Imagem anotada", styles["PSSmall"])]],
                colWidths=[8.6 * cm, 8.6 * cm],
            )
            pair.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            story.append(pair)
        elif original:
            story.append(original)
            story.append(Paragraph("Foto analisada (imagem anotada indisponível)", styles["PSSmall"]))

        story.append(Spacer(1, 8))
        if photo.error:
            story.append(Paragraph(f"Não foi possível analisar esta vista: {photo.error}", styles["PSWarn"]))
        elif photo.metrics_json:
            metrics = json.loads(photo.metrics_json).get("metrics", [])
            story.append(Paragraph("Tabela de achados", styles["PSHeading"]))
            story.append(_metrics_table(metrics, styles))
            story.append(Spacer(1, 6))
            story.append(Paragraph(
                "Medidas estimadas por imagem 2D — achados visuais aproximados.", styles["PSSmall"]))

    # Observações clínicas
    story.append(PageBreak())
    story.append(Paragraph("Observações clínicas", styles["PSHeading"]))
    story.append(Paragraph(
        exam.clinical_notes or "Sem observações registradas para este exame.", styles["PSBody"]))
    story.append(Paragraph(
        "Os achados descritos acima necessitam correlação com avaliação física presencial. "
        "Padrões classificados como \"assimetria sugestiva\" indicam apenas hipóteses visuais "
        "a serem confirmadas ou descartadas pelo profissional responsável.", styles["PSBody"]))

    # Limitações
    story.append(Paragraph("Limitações da análise", styles["PSHeading"]))
    for item in LIMITATIONS:
        story.append(Paragraph(f"• {item}", styles["PSBody"]))

    # Aviso legal
    story.append(Spacer(1, 14))
    story.append(Paragraph(f"<b>AVISO IMPORTANTE:</b> {DISCLAIMER}", styles["PSWarn"]))

    doc.build(story)
    return out_path
