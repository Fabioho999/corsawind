"""Configurações centrais do PostureScan AI."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
ANNOTATED_DIR = STORAGE_DIR / "annotated"
REPORTS_DIR = STORAGE_DIR / "reports"
DATABASE_URL = f"sqlite:///{BASE_DIR / 'posturescan.db'}"

# Vistas aceitas no exame postural
VIEWS = ("anterior", "posterior", "lateral_direita", "lateral_esquerda")
FRONTAL_VIEWS = ("anterior", "posterior")
LATERAL_VIEWS = ("lateral_direita", "lateral_esquerda")

VIEW_LABELS = {
    "anterior": "Vista Anterior",
    "posterior": "Vista Posterior",
    "lateral_direita": "Vista Lateral Direita",
    "lateral_esquerda": "Vista Lateral Esquerda",
}

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_MB = 15

# Orientações de padronização exibidas no frontend e no PDF
EXAM_GUIDELINES = [
    "Fundo liso e de cor uniforme, sem objetos atrás do paciente.",
    "Câmera posicionada na altura da pelve ou do umbigo do paciente.",
    "Paciente em posição ortostática (em pé, postura natural e relaxada).",
    "Pés descalços e totalmente visíveis na foto.",
    "Corpo inteiro enquadrado, da cabeça aos pés, com margem nas bordas.",
    "Boa iluminação, sem sombras fortes ou contraluz.",
    "Roupas ajustadas ao corpo para permitir visualização dos pontos anatômicos.",
]

for _d in (UPLOADS_DIR, ANNOTATED_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
