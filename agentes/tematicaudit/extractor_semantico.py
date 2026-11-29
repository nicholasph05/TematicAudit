"""Extracción de metadatos semánticos de un HTML: JSON-LD, Open Graph, RDFa, microdatos
y etiquetas estructurales de HTML5."""
import json
import re
from collections import Counter

from bs4 import BeautifulSoup

ETIQUETAS_HTML5 = ["header", "nav", "main", "article", "section", "aside", "footer"]
_PREFIJOS_SCHEMA = re.compile(r"^(https?://schema\.org/|schema:)", re.I)


def normalizar_tipo(tipo: str) -> str:
    """'https://schema.org/MedicalClinic' | 'schema:MedicalClinic' -> 'MedicalClinic'."""
    return _PREFIJOS_SCHEMA.sub("", tipo.strip()).rstrip("/")


def _tipos_jsonld(nodo, salida: list[str]) -> None:
    """Recorre el JSON-LD completo (incluye @graph y objetos anidados como contactPoint)."""
    if isinstance(nodo, list):
        for n in nodo:
            _tipos_jsonld(n, salida)
    elif isinstance(nodo, dict):
        tipo = nodo.get("@type")
        if isinstance(tipo, str):
            salida.append(normalizar_tipo(tipo))
        elif isinstance(tipo, list):
            salida.extend(normalizar_tipo(t) for t in tipo if isinstance(t, str))
        for clave, valor in nodo.items():
            if clave != "@type":
                _tipos_jsonld(valor, salida)


def extraer(html: str) -> dict:
    sopa = BeautifulSoup(html, "html.parser")
    tipos: list[dict] = []
    errores: list[str] = []

    # JSON-LD
    bloques = sopa.find_all("script", attrs={"type": re.compile("ld\\+json", re.I)})
    for b in bloques:
        try:
            datos = json.loads(b.string or b.get_text() or "{}")
        except json.JSONDecodeError as e:
            errores.append(f"JSON-LD mal formado: {e.msg} (línea {e.lineno})")
            continue
        encontrados: list[str] = []
        _tipos_jsonld(datos, encontrados)
        tipos += [{"tipo": t, "fuente": "JSON-LD"} for t in encontrados]

    # RDFa (typeof) y microdatos (itemtype)
    for el in sopa.find_all(attrs={"typeof": True}):
        tipos += [{"tipo": normalizar_tipo(t), "fuente": "RDFa"} for t in el["typeof"].split()]
    for el in sopa.find_all(attrs={"itemtype": True}):
        tipos += [{"tipo": normalizar_tipo(t), "fuente": "Microdatos"} for t in el["itemtype"].split()]

    # Open Graph
    open_graph = {}
    for m in sopa.find_all("meta"):
        prop = (m.get("property") or m.get("name") or "").strip()
        if prop.lower().startswith("og:") and m.get("content"):
            open_graph[prop.lower()] = m["content"].strip()

    titulo = sopa.title.get_text(strip=True) if sopa.title else ""
    desc = sopa.find("meta", attrs={"name": re.compile("^description$", re.I)})
    html_tag = sopa.find("html")

    return {
        "tipos": tipos,
        "conteo": dict(Counter(t["fuente"] for t in tipos)),
        "jsonldBloques": len(bloques),
        "openGraph": open_graph,
        "etiquetasHTML5": {e: len(sopa.find_all(e)) for e in ETIQUETAS_HTML5},
        "titulo": titulo,
        "descripcion": desc.get("content", "").strip() if desc else "",
        "idioma": html_tag.get("lang", "") if html_tag else "",
        "errores": errores,
    }
