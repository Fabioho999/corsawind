"""Cálculo de métricas posturais a partir dos landmarks 2D.

Todas as medidas são estimativas por imagem 2D e dependem da padronização
da foto. Nenhuma métrica constitui diagnóstico: os textos usam linguagem
sugestiva ("assimetria sugestiva", "padrão compatível com") e recomendam
correlação com avaliação física presencial.
"""
import math

from .pose_detection import (
    LEFT_ANKLE, LEFT_EAR, LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER,
    RIGHT_ANKLE, RIGHT_EAR, RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER,
    Landmark,
)

DISCLAIMER = (
    "Medidas estimadas por imagem 2D. Achados visuais aproximados que "
    "necessitam correlação com avaliação física presencial."
)


def _mid(a: Landmark, b: Landmark) -> tuple[float, float]:
    return ((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)


def _angle_from_horizontal(a: Landmark, b: Landmark) -> float:
    """Ângulo (graus) da reta a-b em relação à horizontal."""
    return math.degrees(math.atan2(b.y - a.y, b.x - a.x))


def _angle_from_vertical(top: tuple[float, float], bottom: tuple[float, float]) -> float:
    """Ângulo (graus) da reta em relação à vertical. Positivo = topo à direita da base."""
    dx = top[0] - bottom[0]
    dy = bottom[1] - top[1]  # eixo y da imagem cresce para baixo
    if dy == 0:
        return 90.0 if dx > 0 else -90.0
    return math.degrees(math.atan2(dx, dy))


def _body_scale(lms: dict[int, Landmark]) -> float:
    """Escala corporal em pixels: distância vertical ombros-tornozelos.

    Usada para normalizar diferenças em % da altura corporal visível,
    tornando as métricas comparáveis entre fotos de resoluções diferentes.
    """
    shoulders_y = (lms[LEFT_SHOULDER].y + lms[RIGHT_SHOULDER].y) / 2.0
    ankles_y = (lms[LEFT_ANKLE].y + lms[RIGHT_ANKLE].y) / 2.0
    return max(abs(ankles_y - shoulders_y), 1.0)


def _grade(value: float, mild: float, moderate: float) -> str:
    v = abs(value)
    if v < mild:
        return "dentro da variação esperada"
    if v < moderate:
        return "assimetria leve sugestiva"
    return "assimetria moderada sugestiva — necessita correlação com avaliação física"


def _metric(name: str, value: float, unit: str, grade: str, description: str) -> dict:
    return {
        "name": name,
        "value": round(value, 2),
        "unit": unit,
        "classification": grade,
        "description": description,
    }


def analyze_frontal(lms: dict[int, Landmark]) -> list[dict]:
    """Métricas das vistas anterior e posterior."""
    scale = _body_scale(lms)
    metrics: list[dict] = []

    # 1. Diferença de altura entre ombros
    shoulder_diff_px = lms[LEFT_SHOULDER].y - lms[RIGHT_SHOULDER].y
    shoulder_diff_pct = 100.0 * shoulder_diff_px / scale
    shoulder_angle = _angle_from_horizontal(lms[RIGHT_SHOULDER], lms[LEFT_SHOULDER])
    side = "esquerdo mais baixo" if shoulder_diff_px > 0 else "direito mais baixo"
    metrics.append(_metric(
        "Diferença de altura entre ombros",
        shoulder_angle, "°",
        _grade(shoulder_angle, 1.5, 3.5),
        f"Desnível estimado de {abs(shoulder_diff_pct):.1f}% da altura corporal visível "
        f"(ombro {side}). Achado visual aproximado.",
    ))

    # 2. Diferença de altura entre quadris (inclinação pélvica aparente frontal)
    hip_diff_px = lms[LEFT_HIP].y - lms[RIGHT_HIP].y
    hip_diff_pct = 100.0 * hip_diff_px / scale
    hip_angle = _angle_from_horizontal(lms[RIGHT_HIP], lms[LEFT_HIP])
    side = "esquerdo mais baixo" if hip_diff_px > 0 else "direito mais baixo"
    metrics.append(_metric(
        "Diferença de altura entre quadris",
        hip_angle, "°",
        _grade(hip_angle, 1.5, 3.5),
        f"Desnível estimado de {abs(hip_diff_pct):.1f}% da altura corporal visível "
        f"(quadril {side}). Padrão compatível com obliquidade pélvica aparente.",
    ))

    # 3. Inclinação da cabeça (linha entre orelhas vs. horizontal)
    head_angle = _angle_from_horizontal(lms[RIGHT_EAR], lms[LEFT_EAR])
    metrics.append(_metric(
        "Inclinação da cabeça",
        head_angle, "°",
        _grade(head_angle, 2.0, 5.0),
        "Ângulo da linha bi-auricular em relação à horizontal. "
        "Medida estimada por imagem 2D.",
    ))

    # 4. Inclinação do tronco (ponto médio dos ombros vs. ponto médio dos quadris)
    mid_shoulder = _mid(lms[LEFT_SHOULDER], lms[RIGHT_SHOULDER])
    mid_hip = _mid(lms[LEFT_HIP], lms[RIGHT_HIP])
    trunk_angle = _angle_from_vertical(mid_shoulder, mid_hip)
    metrics.append(_metric(
        "Inclinação do tronco",
        trunk_angle, "°",
        _grade(trunk_angle, 2.0, 4.0),
        "Desvio da linha média do tronco em relação à vertical. "
        "Valores positivos indicam inclinação para a direita da imagem.",
    ))

    # 5. Assimetria de joelhos
    knee_diff_px = lms[LEFT_KNEE].y - lms[RIGHT_KNEE].y
    knee_diff_pct = 100.0 * knee_diff_px / scale
    metrics.append(_metric(
        "Assimetria de joelhos",
        knee_diff_pct, "%",
        _grade(knee_diff_pct, 1.5, 3.0),
        "Diferença de altura entre os joelhos em % da altura corporal visível. "
        "Achado visual aproximado.",
    ))

    # 6. Alinhamento tornozelo-joelho-quadril (cada lado)
    for label, hip, knee, ankle in (
        ("esquerdo", LEFT_HIP, LEFT_KNEE, LEFT_ANKLE),
        ("direito", RIGHT_HIP, RIGHT_KNEE, RIGHT_ANKLE),
    ):
        hip_ankle_line_x = (lms[hip].x + lms[ankle].x) / 2.0
        deviation_px = lms[knee].x - hip_ankle_line_x
        deviation_pct = 100.0 * deviation_px / scale
        metrics.append(_metric(
            f"Alinhamento tornozelo-joelho-quadril ({label})",
            deviation_pct, "%",
            _grade(deviation_pct, 1.5, 3.0),
            "Desvio horizontal do joelho em relação à linha quadril-tornozelo. "
            "Padrão compatível com tendência a valgo/varo aparente quando aumentado.",
        ))

    # 7. Deslocamento do centro corporal aproximado
    mid_ankle = _mid(lms[LEFT_ANKLE], lms[RIGHT_ANKLE])
    body_center_x = (mid_shoulder[0] + mid_hip[0]) / 2.0
    center_shift_pct = 100.0 * (body_center_x - mid_ankle[0]) / scale
    metrics.append(_metric(
        "Deslocamento do centro corporal aproximado",
        center_shift_pct, "%",
        _grade(center_shift_pct, 2.0, 4.0),
        "Desvio horizontal do centro tronco-pelve em relação à base de apoio "
        "(ponto médio dos tornozelos). Medida estimada por imagem 2D.",
    ))

    return metrics


def analyze_lateral(lms: dict[int, Landmark], side: str) -> list[dict]:
    """Métricas das vistas laterais. `side` é 'direita' ou 'esquerda'."""
    scale = _body_scale(lms)
    metrics: list[dict] = []

    # Na vista lateral usamos os landmarks do lado voltado para a câmera.
    if side == "direita":
        ear, shoulder, hip, knee, ankle = RIGHT_EAR, RIGHT_SHOULDER, RIGHT_HIP, RIGHT_KNEE, RIGHT_ANKLE
    else:
        ear, shoulder, hip, knee, ankle = LEFT_EAR, LEFT_SHOULDER, LEFT_HIP, LEFT_KNEE, LEFT_ANKLE

    # 1. Anteriorização da cabeça (ângulo orelha-ombro vs. vertical)
    fwd_head_angle = _angle_from_vertical((lms[ear].x, lms[ear].y), (lms[shoulder].x, lms[shoulder].y))
    metrics.append(_metric(
        "Anteriorização da cabeça",
        abs(fwd_head_angle), "°",
        _grade(fwd_head_angle, 8.0, 15.0),
        "Ângulo da linha trago-acrômio aproximada em relação à vertical. "
        "Valores aumentados sugerem padrão compatível com anteriorização da cabeça. "
        "Medida estimada por imagem 2D.",
    ))

    # 2. Projeção do ombro (deslocamento horizontal do ombro sobre o quadril)
    shoulder_proj_pct = 100.0 * (lms[shoulder].x - lms[hip].x) / scale
    metrics.append(_metric(
        "Projeção do ombro",
        shoulder_proj_pct, "%",
        _grade(shoulder_proj_pct, 3.0, 6.0),
        "Deslocamento horizontal do ombro em relação ao quadril, em % da altura "
        "corporal visível. Achado visual aproximado de protração/retração.",
    ))

    # 3. Inclinação do tronco lateral (ombro-quadril vs. vertical)
    trunk_angle = _angle_from_vertical((lms[shoulder].x, lms[shoulder].y), (lms[hip].x, lms[hip].y))
    metrics.append(_metric(
        "Inclinação do tronco (sagital)",
        trunk_angle, "°",
        _grade(trunk_angle, 3.0, 6.0),
        "Ângulo da linha ombro-quadril em relação à vertical no plano sagital.",
    ))

    # 4. Inclinação pélvica aparente (ângulo quadril-joelho vs. vertical)
    pelvic_angle = _angle_from_vertical((lms[hip].x, lms[hip].y), (lms[knee].x, lms[knee].y))
    metrics.append(_metric(
        "Inclinação pélvica aparente",
        pelvic_angle, "°",
        _grade(pelvic_angle, 4.0, 8.0),
        "Estimativa indireta a partir do segmento quadril-joelho em relação à "
        "vertical. Achado visual aproximado — a inclinação pélvica real exige "
        "palpação de referências ósseas em avaliação presencial.",
    ))

    # 5. Deslocamento do centro corporal aproximado (linha de prumo pelo tornozelo)
    center_x = (lms[shoulder].x + lms[hip].x) / 2.0
    center_shift_pct = 100.0 * (center_x - lms[ankle].x) / scale
    metrics.append(_metric(
        "Deslocamento do centro corporal aproximado",
        center_shift_pct, "%",
        _grade(center_shift_pct, 3.0, 6.0),
        "Desvio horizontal do centro tronco-pelve em relação à linha de prumo "
        "que passa pelo tornozelo. Medida estimada por imagem 2D.",
    ))

    return metrics


def analyze_view(view: str, lms: dict[int, Landmark]) -> dict:
    """Roteia a análise pela vista e agrega o resultado."""
    if view in ("anterior", "posterior"):
        metrics = analyze_frontal(lms)
    elif view == "lateral_direita":
        metrics = analyze_lateral(lms, "direita")
    elif view == "lateral_esquerda":
        metrics = analyze_lateral(lms, "esquerda")
    else:
        raise ValueError(f"Vista desconhecida: {view}")

    return {"view": view, "metrics": metrics, "disclaimer": DISCLAIMER}
