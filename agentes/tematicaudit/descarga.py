"""Descarga de una página y de sus hojas de estilo."""
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from . import config

AGENTE_HTTP = "TematicAudit/1.0 (auditoria academica de sitios web)"
MAX_BYTES = 3 * 1024 * 1024


class ErrorDescarga(Exception):
    """La URL no responde, no es HTML o devuelve un código de error."""


@dataclass
class Pagina:
    url: str
    html: str
    css_externo: list[str] = field(default_factory=list)


def validar_url(url: str) -> str:
    partes = urlparse(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorDescarga("La URL debe empezar por http:// o https://")
    return url


def _get(cliente: httpx.Client, url: str) -> httpx.Response:
    try:
        r = cliente.get(url)
    except httpx.TimeoutException as e:
        raise ErrorDescarga(f"Tiempo agotado al descargar {url}") from e
    except httpx.HTTPError as e:
        raise ErrorDescarga(f"No se pudo conectar con {url}: {e.__class__.__name__}") from e
    if r.status_code >= 400:
        raise ErrorDescarga(f"{url} respondió con el código HTTP {r.status_code}")
    if len(r.content) > MAX_BYTES:
        raise ErrorDescarga(f"{url} supera el tamaño máximo de {MAX_BYTES // 1024 // 1024} MB")
    return r


def descargar(url: str, con_css: bool = False) -> Pagina:
    """Descarga el HTML. Con con_css=True también trae las hojas de estilo enlazadas."""
    validar_url(url)
    with httpx.Client(timeout=config.TIMEOUT_DESCARGA, follow_redirects=True,
                      headers={"User-Agent": AGENTE_HTTP}) as cliente:
        r = _get(cliente, url)
        tipo = r.headers.get("content-type", "")
        if "html" not in tipo and not r.text.lstrip().lower().startswith(("<!doctype", "<html")):
            raise ErrorDescarga(f"{url} no devolvió HTML (Content-Type: {tipo or 'desconocido'})")
        pagina = Pagina(url=str(r.url), html=r.text)
        if con_css:
            sopa = BeautifulSoup(r.text, "html.parser")
            enlaces = [l.get("href") for l in sopa.find_all("link", href=True)
                       if "stylesheet" in [v.lower() for v in (l.get("rel") or [])]]
            for href in enlaces[:config.MAX_HOJAS_CSS]:
                destino = urljoin(pagina.url, href)
                if "fonts.googleapis.com" in destino:
                    continue  # se interpreta desde el enlace, no hace falta descargarlo
                try:
                    pagina.css_externo.append(_get(cliente, destino).text)
                except ErrorDescarga:
                    continue  # una hoja de estilo caída no invalida la auditoría
        return pagina
