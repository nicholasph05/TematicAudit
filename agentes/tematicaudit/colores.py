"""Utilidades de color: conversión HEX/RGB -> CIELAB, distancia ΔE (CIE76)
y contraste WCAG 2.x."""
import math
import re

NOMBRADOS = {
    "white": "#FFFFFF", "black": "#000000", "red": "#FF0000", "blue": "#0000FF",
    "green": "#008000", "yellow": "#FFFF00", "gray": "#808080", "grey": "#808080",
    "navy": "#000080", "maroon": "#800000", "purple": "#800080", "orange": "#FFA500",
    "magenta": "#FF00FF", "fuchsia": "#FF00FF", "lime": "#00FF00", "teal": "#008080",
    "silver": "#C0C0C0", "aqua": "#00FFFF", "cyan": "#00FFFF", "pink": "#FFC0CB",
}

_HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
_RGB = re.compile(r"rgba?\(\s*([\d.]+%?)[\s,]+([\d.]+%?)[\s,]+([\d.]+%?)(?:[\s,/]+([\d.]+%?))?\s*\)", re.I)
_NOMBRE = re.compile(r"(?<![\w-])(" + "|".join(NOMBRADOS) + r")(?![\w-])", re.I)


def _canal(v: str) -> int:
    return round(float(v[:-1]) * 2.55) if v.endswith("%") else round(float(v))


def _alfa(v: str | None) -> float:
    if v is None:
        return 1.0
    return float(v[:-1]) / 100 if v.endswith("%") else float(v)


def colores_en(valor: str) -> list[str]:
    """Todos los colores (como #RRGGBB) que aparecen en un valor CSS.
    Se descartan los casi transparentes (alfa < 0.5)."""
    encontrados = []
    for m in _HEX.finditer(valor):
        h = m.group(0)[1:]
        if len(h) in (3, 4):
            if len(h) == 4 and int(h[3], 16) < 8:
                continue
            h = "".join(c * 2 for c in h[:3])
        elif len(h) == 8:
            if int(h[6:], 16) < 128:
                continue
            h = h[:6]
        encontrados.append("#" + h.upper())
    for m in _RGB.finditer(valor):
        if _alfa(m.group(4)) < 0.5:
            continue
        r, g, b = (_canal(m.group(i)) for i in (1, 2, 3))
        encontrados.append(f"#{min(r,255):02X}{min(g,255):02X}{min(b,255):02X}")
    for m in _NOMBRE.finditer(valor):
        encontrados.append(NOMBRADOS[m.group(1).lower()])
    return encontrados


def hex_a_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lineal(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_a_lab(h: str) -> tuple[float, float, float]:
    r, g, b = (_lineal(c) for c in hex_a_rgb(h))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 1.00000
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(h1: str, h2: str) -> float:
    """Distancia perceptual CIE76: ~2 apenas perceptible, >50 colores muy distintos."""
    return math.dist(hex_a_lab(h1), hex_a_lab(h2))


def croma(h: str) -> float:
    _, a, b = hex_a_lab(h)
    return math.hypot(a, b)


def es_neutro(h: str) -> bool:
    """Blancos, negros y grises (croma bajo)."""
    return croma(h) < 10


def luminancia(h: str) -> float:
    r, g, b = (_lineal(c) for c in hex_a_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(h1: str, h2: str) -> float:
    """Razón de contraste WCAG: de 1 (iguales) a 21 (negro sobre blanco)."""
    l1, l2 = sorted((luminancia(h1), luminancia(h2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)
