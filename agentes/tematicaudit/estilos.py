"""Extracción de estilos de una página: colores, familias tipográficas, tamaño de letra
y pares de color texto/fondo, a partir de <style>, atributos style y hojas enlazadas."""
import re
from collections import Counter
from statistics import median
from urllib.parse import parse_qs, unquote, urlparse

from bs4 import BeautifulSoup

from .colores import colores_en, contraste

GENERICAS = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif",
             "ui-serif", "-apple-system", "blinkmacsystemfont", "inherit", "initial", "unset"}

_COMENTARIO = re.compile(r"/\*.*?\*/", re.S)
_REGLA = re.compile(r"([^{}]+)\{([^{}]*)\}")
_VAR_DEF = re.compile(r"(--[\w-]+)\s*:\s*([^;]+)")
_VAR_USO = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)")


def _declaraciones(bloque: str) -> dict[str, str]:
    d = {}
    for parte in bloque.split(";"):
        if ":" in parte:
            k, v = parte.split(":", 1)
            d[k.strip().lower()] = v.replace("!important", "").strip()
    return d


def _resolver(valor: str, variables: dict[str, str], prof: int = 0) -> str:
    if prof > 5 or "var(" not in valor:
        return valor
    return _resolver(_VAR_USO.sub(lambda m: variables.get(m.group(1), m.group(2) or ""), valor),
                     variables, prof + 1)


def _familias(valor: str) -> list[str]:
    return [f.strip().strip("'\"") for f in valor.split(",") if f.strip()]


def _tamano_px(valor: str) -> float | None:
    m = re.match(r"\s*([\d.]+)\s*(px|rem|em|%|pt)?", valor)
    if not m:
        return None
    n, u = float(m.group(1)), (m.group(2) or "px")
    return {"px": n, "rem": n * 16, "em": n * 16, "%": n * 0.16, "pt": n * 4 / 3}[u]


def _fuentes_google(sopa: BeautifulSoup) -> list[str]:
    familias = []
    for link in sopa.find_all("link", href=True):
        url = link["href"]
        if "fonts.googleapis.com" not in url:
            continue
        for fam in parse_qs(urlparse(url).query).get("family", []):
            for f in fam.split("|"):
                familias.append(unquote(f.split(":")[0]).replace("+", " "))
    return familias


def extraer(html: str, css_externo: list[str] | None = None) -> dict:
    sopa = BeautifulSoup(html, "html.parser")
    css = "\n".join([s.get_text() for s in sopa.find_all("style")] + list(css_externo or []))
    css = _COMENTARIO.sub("", css)

    reglas = [(sel.strip(), _declaraciones(dec)) for sel, dec in _REGLA.findall(css)]
    reglas += [("[style]", _declaraciones(el["style"])) for el in sopa.find_all(style=True)]

    variables: dict[str, str] = {}
    for _, dec in reglas:
        for k, v in dec.items():
            if k.startswith("--"):
                variables[k] = v

    conteo_colores: Counter = Counter()
    conteo_fuentes: Counter = Counter()
    pares: list[dict] = []
    color_base, fondo_base, tamano_base = "#000000", "#FFFFFF", None

    for selector, dec in reglas:
        dec = {k: _resolver(v, variables) for k, v in dec.items() if not k.startswith("--")}
        for k, v in dec.items():
            if k in ("color", "background", "background-color", "border-color", "fill", "stroke") \
                    or k.startswith("border"):
                conteo_colores.update(colores_en(v))
        if "font-family" in dec:
            fams = _familias(dec["font-family"])
            if fams:
                conteo_fuentes[fams[0]] += 1
        texto = colores_en(dec.get("color", ""))
        fondo = colores_en(dec.get("background-color", "") or dec.get("background", ""))
        es_base = bool(re.search(r"(^|[\s,])(html|body|:root)([\s,{:]|$)", selector))
        if es_base:
            color_base = texto[0] if texto else color_base
            fondo_base = fondo[0] if fondo else fondo_base
            if "font-size" in dec:
                tamano_base = _tamano_px(dec["font-size"]) or tamano_base
        if texto and fondo and not es_base:
            pares.append({"selector": selector[:60], "texto": texto[0], "fondo": fondo[0],
                          "contraste": round(contraste(texto[0], fondo[0]), 2)})

    pares.insert(0, {"selector": "body", "texto": color_base, "fondo": fondo_base,
                     "contraste": round(contraste(color_base, fondo_base), 2)})
    for f in _fuentes_google(sopa):
        conteo_fuentes[f] += 1

    return {
        "colores": [{"hex": h, "usos": n} for h, n in conteo_colores.most_common(12)],
        "fuentes": [{"familia": f, "usos": n} for f, n in conteo_fuentes.most_common(10)],
        "pares": pares[:20],
        "contrasteBase": pares[0]["contraste"],
        "contrasteMediana": round(median(p["contraste"] for p in pares), 2),
        "contrasteMinimo": min(p["contraste"] for p in pares),
        "tamanoBasePx": tamano_base,
    }
