"""Análise dos achados do nuclei: filtragem, deduplicação e recomendações."""

from __future__ import annotations

import json

from modules.runner import executar_ferramenta
from modules.validation import deduplicar, normalizar_url, severidade_atende

RECOMENDACOES = {
    "critical": "Corrigir imediatamente, isolar o ativo afetado e revisar o acesso exposto.",
    "high": "Corrigir com prioridade, aplicar o patch ou a mitigação e retestar.",
    "medium": "Planejar a correção no próximo ciclo e registrar o risco aceito, se houver.",
    "low": "Avaliar a correção em conjunto com outras melhorias de endurecimento.",
    "info": "Registrar como observação e revisar nas próximas verificações.",
}


def recomendacao_para(severidade: str, template: str = "") -> str:
    base = RECOMENDACOES.get(str(severidade).lower(), RECOMENDACOES["info"])
    if "ssl" in template.lower() or "tls" in template.lower():
        return base + " Revisar a configuração de TLS e os certificados."
    if "exposed" in template.lower() or "panel" in template.lower():
        return base + " Restringir o acesso ao painel e exigir autenticação."
    return base


def parse_nuclei(saida: str, severidade_minima: str = "low") -> list:
    """Extrai achados da saída JSON Lines do nuclei."""
    achados = []
    for linha in saida.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            item = json.loads(linha)
        except json.JSONDecodeError:
            continue
        info = item.get("info", {}) or {}
        severidade = str(info.get("severity", "info")).lower()
        if not severidade_atende(severidade, severidade_minima):
            continue
        url = item.get("matched-at") or item.get("host") or ""
        achados.append(
            {
                "template": item.get("template-id", ""),
                "nome": info.get("name", ""),
                "severidade": severidade,
                "url_afetada": normalizar_url(url) if url else "",
                "evidencia": (item.get("extracted-results") or [""])[0]
                if item.get("extracted-results")
                else "",
                "descricao": info.get("description", ""),
                "referencias": info.get("reference", []),
                "origem": "nuclei",
                "recomendacao": recomendacao_para(
                    severidade, item.get("template-id", "")
                ),
            }
        )
    return deduplicar(achados, chave="url_afetada")


def analisar_com_nuclei(urls: list, config, offline: bool = False):
    """Executa o nuclei sobre as URLs e devolve (achados, status)."""
    if not config.etapa_ativa("nuclei"):
        from modules.runner import ResultadoEtapa

        return [], ResultadoEtapa(
            "nuclei",
            "desabilitado",
            None,
            0.0,
            "",
            0,
            "Etapa nuclei desabilitada na configuração.",
        )
    entrada = "\n".join(u["url"] for u in urls)
    comando = [
        "nuclei",
        "-silent",
        "-jsonl",
        "-list",
        "-",
        "-severity",
        "info,low,medium,high,critical",
        "-concurrency",
        str(config.threads),
        "-rate-limit",
        str(max(1, config.max_requisicoes_por_minuto // 60)),
    ]
    etapa, saida = executar_ferramenta(
        "nuclei",
        comando,
        config.timeout("nuclei"),
        entrada=entrada,
        offline=offline,
        limite_stderr=config.max_caracteres_stderr,
    )
    resultados = (
        parse_nuclei(saida, config.severidade_minima) if etapa.status == "ok" else []
    )
    etapa.quantidade_resultados = len(resultados)
    return resultados, etapa


def resumo_por_severidade(achados: list) -> dict:
    resumo = {s: 0 for s in ("critical", "high", "medium", "low", "info")}
    for achado in achados:
        resumo[achado.get("severidade", "info")] = (
            resumo.get(achado.get("severidade", "info"), 0) + 1
        )
    return resumo
