"""Rastreamento de URLs (katana) a partir dos hosts ativos."""

from __future__ import annotations

from modules.runner import executar_ferramenta
from modules.validation import deduplicar, normalizar_url


def parse_katana(saida: str) -> list:
    """Extrai URLs da saída do katana (uma URL por linha)."""
    urls = []
    for linha in saida.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        if linha.startswith("http://") or linha.startswith("https://"):
            urls.append({"url": normalizar_url(linha), "origem": "katana"})
    return deduplicar(urls, chave="url")


def rastrear_urls(hosts: list, config, offline: bool = False):
    """Executa o katana sobre os hosts ativos e devolve (URLs, status)."""
    if not config.etapa_ativa("katana"):
        from modules.runner import ResultadoEtapa

        return [], ResultadoEtapa(
            "katana",
            "desabilitado",
            None,
            0.0,
            "",
            0,
            "Etapa katana desabilitada na configuração.",
        )
    entrada = "\n".join(h["url"] for h in hosts)
    comando = [
        "katana",
        "-silent",
        "-list",
        "-",
        "-depth",
        str(config.profundidade_rastreamento),
        "-concurrency",
        str(config.threads),
        "-rate-limit",
        str(max(1, config.max_requisicoes_por_minuto // 60)),
    ]
    etapa, saida = executar_ferramenta(
        "katana",
        comando,
        config.timeout("katana"),
        entrada=entrada,
        offline=offline,
        limite_stderr=config.max_caracteres_stderr,
    )
    resultados = parse_katana(saida) if etapa.status == "ok" else []
    resultados = resultados[: config.max_urls_por_alvo]
    etapa.quantidade_resultados = len(resultados)
    return resultados, etapa
