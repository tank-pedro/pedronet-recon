"""Descoberta de subdomínios (subfinder) e validação de hosts (httpx)."""

from __future__ import annotations

import json

from modules.runner import executar_ferramenta
from modules.validation import (
    deduplicar,
    dominio_no_escopo,
    normalizar_url,
    validar_dominio,
)


def parse_subfinder(saida: str) -> list:
    """Extrai subdomínios da saída do subfinder (um por linha)."""
    dominios = []
    for linha in saida.splitlines():
        nome = linha.strip().lower().rstrip(".")
        if validar_dominio(nome):
            dominios.append({"dominio": nome, "origem": "subfinder"})
    return deduplicar(dominios, chave="dominio")


def parse_httpx(saida: str) -> list:
    """Extrai hosts ativos da saída JSON Lines do httpx."""
    ativos = []
    for linha in saida.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            item = json.loads(linha)
        except json.JSONDecodeError:
            continue
        url = item.get("url") or item.get("input") or ""
        if not url:
            continue
        ativos.append(
            {
                "url": normalizar_url(url),
                "status_http": item.get("status-code"),
                "titulo": item.get("title", ""),
                "origem": "httpx",
            }
        )
    return deduplicar(ativos, chave="url")


def descobrir_subdominios(dominio: str, config, offline: bool = False):
    """Executa o subfinder e devolve (subdomínios, status da etapa)."""
    if not config.etapa_ativa("subfinder"):
        from modules.runner import ResultadoEtapa

        return [], ResultadoEtapa(
            "subfinder",
            "desabilitado",
            None,
            0.0,
            "",
            0,
            "Etapa subfinder desabilitada na configuração.",
        )
    comando = ["subfinder", "-d", dominio, "-silent"]
    etapa, saida = executar_ferramenta(
        "subfinder",
        comando,
        config.timeout("subfinder"),
        offline=offline,
        limite_stderr=config.max_caracteres_stderr,
    )
    resultados = parse_subfinder(saida) if etapa.status == "ok" else []
    etapa.quantidade_resultados = len(resultados)
    return resultados, etapa


def validar_hosts_ativos(subdominios: list, config, offline: bool = False):
    """Executa o httpx sobre os subdomínios e devolve (hosts, status)."""
    if not config.etapa_ativa("httpx"):
        from modules.runner import ResultadoEtapa

        return [], ResultadoEtapa(
            "httpx",
            "desabilitado",
            None,
            0.0,
            "",
            0,
            "Etapa httpx desabilitada na configuração.",
        )
    entrada = "\n".join(d["dominio"] for d in subdominios)
    comando = [
        "httpx",
        "-silent",
        "-json",
        "-threads",
        str(config.threads),
        "-timeout",
        "10",
        "-retries",
        "1",
        "-rate-limit",
        str(max(1, config.max_requisicoes_por_minuto // 60)),
    ]
    etapa, saida = executar_ferramenta(
        "httpx",
        comando,
        config.timeout("httpx"),
        entrada=entrada,
        offline=offline,
        limite_stderr=config.max_caracteres_stderr,
    )
    resultados = parse_httpx(saida) if etapa.status == "ok" else []
    # Mantém apenas hosts dentro do escopo autorizado.
    resultados = [
        r
        for r in resultados
        if dominio_no_escopo(
            r["url"].split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0],
            config.escopo_permitido or [subdominios[0]["dominio"]]
            if subdominios
            else [],
        )
    ]
    etapa.quantidade_resultados = len(resultados)
    return resultados, etapa
