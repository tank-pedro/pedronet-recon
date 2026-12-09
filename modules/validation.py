"""Validação de domínio, normalização de URL e deduplicação.

Cada resultado preserva a origem (ferramenta que o produziu) para
que o relatório final mostre de onde veio cada achado.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse

_DOMINIO_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"[a-z]{2,63}$"
)
_SEVERIDADE_ORDEM = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def validar_dominio(dominio: str) -> bool:
    """True quando o domínio tem formato válido (sem esquema ou porta)."""
    if not dominio or not isinstance(dominio, str):
        return False
    dominio = dominio.strip().lower().rstrip(".")
    if "://" in dominio or "/" in dominio or ":" in dominio:
        return False
    return bool(_DOMINIO_RE.match(dominio))


def dominio_no_escopo(dominio: str, escopo: list) -> bool:
    """True quando o domínio é exatamente um item do escopo ou subdomínio dele."""
    dominio = dominio.strip().lower().rstrip(".")
    for permitido in escopo:
        permitido = str(permitido).strip().lower().rstrip(".")
        if dominio == permitido or dominio.endswith("." + permitido):
            return True
    return False


def normalizar_url(url: str, esquema_padrao: str = "https") -> str:
    """Normaliza uma URL: host em minúsculas, sem fragmento, sem porta padrão."""
    url = url.strip()
    if "://" not in url:
        url = f"{esquema_padrao}://{url}"
    partes = urlparse(url)
    host = partes.hostname.lower() if partes.hostname else ""
    porta = partes.port
    if (partes.scheme == "https" and porta == 443) or (
        partes.scheme == "http" and porta == 80
    ):
        porta = None
    netloc = host + (f":{porta}" if porta else "")
    caminho = partes.path or "/"
    return urlunparse((partes.scheme.lower(), netloc, caminho, "", partes.query, ""))


def deduplicar(resultados: list, chave: str = "url") -> list:
    """Remove duplicados pela chave, preservando a primeira origem registrada."""
    vistos: dict = {}
    for item in resultados:
        valor = item.get(chave) if isinstance(item, dict) else item
        if valor not in vistos:
            vistos[valor] = item
    return list(vistos.values())


def com_origem(valor: str, origem: str, **extras) -> dict:
    """Envolve um valor em um registro com origem e data de coleta."""
    registro = {"valor": valor, "origem": origem}
    registro.update(extras)
    return registro


def severidade_atende(severidade: str, minima: str) -> bool:
    """True quando a severidade é igual ou superior à mínima configurada."""
    return _SEVERIDADE_ORDEM.get(str(severidade).lower(), 0) >= _SEVERIDADE_ORDEM.get(
        str(minima).lower(), 1
    )
