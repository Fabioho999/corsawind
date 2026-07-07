"""Geração da imagem anotada com pontos, linhas e ângulos posturais.

Desenha sobre a foto original:
- pontos articulares detectados;
- linhas horizontais de referência em ombros e pelve;
- linha vertical de referência (linha de prumo);
- ângulos principais da vista.
"""
import math

import cv2
import numpy as np

from .pose_detection import (
    LEFT_ANKLE, LEFT_EAR, LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER,
    NOSE, RIGHT_ANKLE, RIGHT_EAR, RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER,
    Landmark,
)

COLOR_POINT = (80, 200, 60)       # verde — pontos articulares
COLOR_HORIZONTAL = (60, 140, 255)  # laranja — linhas horizontais ombros/pelve
COLOR_VERTICAL = (255, 200, 40)    # ciano — linha vertical de referência
COLOR_SEGMENT = (230, 80, 200)     # magenta — segmentos corporais
COLOR_TEXT_BG = (30, 30, 30)

JOINTS = (
    NOSE, LEFT_EAR, RIGHT_EAR, LEFT_SHOULDER, RIGHT_SHOULDER,
    LEFT_HIP, RIGHT_HIP, LEFT_KNEE, RIGHT_KNEE, LEFT_ANKLE, RIGHT_ANKLE,
)

SEGMENTS = (
    (LEFT_SHOULDER, LEFT_HIP), (RIGHT_SHOULDER, RIGHT_HIP),
    (LEFT_HIP, LEFT_KNEE), (RIGHT_HIP, RIGHT_KNEE),
    (LEFT_KNEE, LEFT_ANKLE), (RIGHT_KNEE, RIGHT_ANKLE),
)


def _pt(lm: Landmark) -> tuple[int, int]:
    return int(round(lm.x)), int(round(lm.y))


def _thickness(width: int) -> int:
    return max(2, width // 500)


def _label(img: np.ndarray, text: str, org: tuple[int, int], scale: float) -> None:
    """Texto com fundo escuro para legibilidade sobre a foto."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(text, font, scale, 2)
    x, y = org
    x = min(max(x, 4), img.shape[1] - tw - 4)
    y = min(max(y, th + 4), img.shape[0] - 4)
    cv2.rectangle(img, (x - 3, y - th - 3), (x + tw + 3, y + baseline + 3), COLOR_TEXT_BG, -1)
    cv2.putText(img, text, (x, y), font, scale, (255, 255, 255), 2, cv2.LINE_AA)


def _angle_deg(a: tuple[int, int], b: tuple[int, int]) -> float:
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def annotate_image(image_path: str, lms: dict[int, Landmark], view: str, out_path: str) -> None:
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Não foi possível ler a imagem para anotação.")

    h, w = img.shape[:2]
    t = _thickness(w)
    font_scale = max(0.5, w / 1400.0)
    is_frontal = view in ("anterior", "posterior")

    # Linha vertical de referência (linha de prumo)
    if is_frontal:
        mid_ankle_x = int(round((lms[LEFT_ANKLE].x + lms[RIGHT_ANKLE].x) / 2.0))
    else:
        ankle = RIGHT_ANKLE if view == "lateral_direita" else LEFT_ANKLE
        mid_ankle_x = int(round(lms[ankle].x))
    cv2.line(img, (mid_ankle_x, 0), (mid_ankle_x, h), COLOR_VERTICAL, t, cv2.LINE_AA)
    _label(img, "Linha de referencia vertical", (mid_ankle_x + 8, 30), font_scale)

    # Segmentos corporais
    for a, b in SEGMENTS:
        cv2.line(img, _pt(lms[a]), _pt(lms[b]), COLOR_SEGMENT, t, cv2.LINE_AA)

    # Linhas horizontais em ombros e pelve + ângulos
    for name, left_i, right_i in (("Ombros", LEFT_SHOULDER, RIGHT_SHOULDER), ("Pelve", LEFT_HIP, RIGHT_HIP)):
        p_left, p_right = _pt(lms[left_i]), _pt(lms[right_i])
        cv2.line(img, p_left, p_right, COLOR_HORIZONTAL, t, cv2.LINE_AA)
        # Linha horizontal de referência tracejada na altura média
        y_ref = (p_left[1] + p_right[1]) // 2
        for x0 in range(0, w, 24):
            cv2.line(img, (x0, y_ref), (min(x0 + 12, w), y_ref), COLOR_HORIZONTAL, max(1, t - 1), cv2.LINE_AA)
        if is_frontal:
            angle = _angle_deg(p_right, p_left)
            _label(img, f"{name}: {angle:+.1f} graus", (min(p_left[0], p_right[0]), y_ref - 12), font_scale)

    # Ângulos principais das vistas laterais
    if not is_frontal:
        side_lms = (RIGHT_EAR, RIGHT_SHOULDER, RIGHT_HIP, RIGHT_KNEE) if view == "lateral_direita" \
            else (LEFT_EAR, LEFT_SHOULDER, LEFT_HIP, LEFT_KNEE)
        ear, shoulder, hip, knee = (_pt(lms[i]) for i in side_lms)

        cv2.line(img, ear, shoulder, COLOR_HORIZONTAL, t, cv2.LINE_AA)
        head_angle = abs(math.degrees(math.atan2(shoulder[0] - ear[0], shoulder[1] - ear[1])))
        _label(img, f"Cabeca: {head_angle:.1f} graus da vertical", (ear[0] + 10, ear[1]), font_scale)

        trunk_angle = math.degrees(math.atan2(shoulder[0] - hip[0], hip[1] - shoulder[1]))
        _label(img, f"Tronco: {trunk_angle:+.1f} graus", (shoulder[0] + 10, (shoulder[1] + hip[1]) // 2), font_scale)

        pelvic_angle = math.degrees(math.atan2(hip[0] - knee[0], knee[1] - hip[1]))
        _label(img, f"Pelve aparente: {pelvic_angle:+.1f} graus", (hip[0] + 10, hip[1] + 30), font_scale)

    # Pontos articulares por cima de tudo
    for i in JOINTS:
        cv2.circle(img, _pt(lms[i]), t * 3, COLOR_POINT, -1, cv2.LINE_AA)
        cv2.circle(img, _pt(lms[i]), t * 3, (255, 255, 255), max(1, t - 1), cv2.LINE_AA)

    ok = cv2.imwrite(out_path, img)
    if not ok:
        raise ValueError("Falha ao salvar a imagem anotada.")
