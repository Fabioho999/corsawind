"""Detecção de landmarks corporais com MediaPipe Pose (Tasks API).

Usa o PoseLandmarker em modo de imagem estática e devolve os pontos em
coordenadas de pixel, junto com a visibilidade estimada de cada ponto.

O arquivo de modelo (.task) é baixado automaticamente na primeira análise
para storage/models/. Para ambientes sem internet, baixe manualmente o
modelo (URL em MODEL_URL) e salve no caminho indicado por MODEL_PATH.
"""
import threading
import urllib.request
from dataclasses import dataclass

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

from ..config import STORAGE_DIR

# Índices do MediaPipe Pose usados na análise postural
NOSE = 0
LEFT_EAR, RIGHT_EAR = 7, 8
LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12
LEFT_HIP, RIGHT_HIP = 23, 24
LEFT_KNEE, RIGHT_KNEE = 25, 26
LEFT_ANKLE, RIGHT_ANKLE = 27, 28
LEFT_HEEL, RIGHT_HEEL = 29, 30
LEFT_FOOT, RIGHT_FOOT = 31, 32

REQUIRED_LANDMARKS = (
    NOSE, LEFT_EAR, RIGHT_EAR, LEFT_SHOULDER, RIGHT_SHOULDER,
    LEFT_HIP, RIGHT_HIP, LEFT_KNEE, RIGHT_KNEE, LEFT_ANKLE, RIGHT_ANKLE,
)

MIN_VISIBILITY = 0.35

# Modelo "heavy": maior precisão para imagens estáticas (análise postural)
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task"
)
MODELS_DIR = STORAGE_DIR / "models"
MODEL_PATH = MODELS_DIR / "pose_landmarker_heavy.task"

_detector = None
_detector_lock = threading.Lock()


@dataclass
class Landmark:
    x: float  # pixels
    y: float  # pixels
    visibility: float

    def as_dict(self) -> dict:
        return {"x": round(self.x, 2), "y": round(self.y, 2), "visibility": round(self.visibility, 3)}


class PoseDetectionError(Exception):
    """Falha ao detectar o corpo na imagem."""


def _ensure_model() -> str:
    if MODEL_PATH.exists():
        return str(MODEL_PATH)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MODEL_PATH.with_suffix(".download")
    try:
        urllib.request.urlretrieve(MODEL_URL, tmp)  # noqa: S310 — URL fixa e https
        tmp.rename(MODEL_PATH)
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        raise PoseDetectionError(
            "Não foi possível baixar o modelo do MediaPipe Pose. "
            f"Baixe manualmente {MODEL_URL} e salve em {MODEL_PATH}. Detalhe: {exc}"
        ) from exc
    return str(MODEL_PATH)


def _get_detector() -> vision.PoseLandmarker:
    global _detector
    with _detector_lock:
        if _detector is None:
            options = vision.PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=_ensure_model()),
                running_mode=vision.RunningMode.IMAGE,
                num_poses=1,
                min_pose_detection_confidence=0.5,
                output_segmentation_masks=False,
            )
            _detector = vision.PoseLandmarker.create_from_options(options)
        return _detector


def detect_landmarks(image_path: str) -> tuple[dict[int, Landmark], tuple[int, int]]:
    """Detecta os landmarks na imagem.

    Retorna (landmarks indexados pelo índice MediaPipe, (largura, altura)).
    Levanta PoseDetectionError se o corpo não for detectado ou se pontos
    essenciais estiverem ocultos.
    """
    image = cv2.imread(image_path)
    if image is None:
        raise PoseDetectionError("Não foi possível ler a imagem enviada.")

    height, width = image.shape[:2]
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    detector = _get_detector()
    with _detector_lock:  # o PoseLandmarker não é thread-safe
        result = detector.detect(mp_image)

    if not result.pose_landmarks:
        raise PoseDetectionError(
            "Nenhum corpo detectado na imagem. Verifique enquadramento, iluminação e fundo."
        )

    landmarks: dict[int, Landmark] = {}
    for idx, lm in enumerate(result.pose_landmarks[0]):
        visibility = lm.visibility if lm.visibility is not None else 1.0
        landmarks[idx] = Landmark(x=lm.x * width, y=lm.y * height, visibility=visibility)

    missing = [i for i in REQUIRED_LANDMARKS if landmarks[i].visibility < MIN_VISIBILITY]
    if len(missing) > 4:
        raise PoseDetectionError(
            "Pontos anatômicos essenciais não estão visíveis. "
            "Confirme que o corpo inteiro (incluindo os pés) aparece na foto."
        )

    return landmarks, (width, height)
