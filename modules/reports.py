"""Geração de relatórios JSON, Markdown e HTML."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path

from modules.analysis import resumo_por_severidade
from modules.config import SCHEMA_VERSION


def montar_resultado(
    dominio: str,
    subdominios: list,
    hosts: list,
    urls: list,
    achados: list,
    etapas: list,
    data_coleta: str | None = None,
) -> dict:
    """Monta o resultado versionado (schema_version) com a origem de cada item."""
    return {
        "schema_version": SCHEMA_VERSION,
        "dominio": dominio,
        "data_coleta": data_coleta or datetime.now(timezone.utc).isoformat(),
        "subdominios": subdominios,
        "hosts_ativos": hosts,
        "urls": urls,
        "achados": achados,
        "resumo_severidade": resumo_por_severidade(achados),
        "etapas": [e.para_dict() if hasattr(e, "para_dict") else e for e in etapas],
    }


def gerar_markdown(resultado: dict) -> str:
    linhas = [f"# Relatório PedroNet Recon — {resultado['dominio']}", ""]
    linhas.append(f"- **Data de coleta:** {resultado['data_coleta']}")
    linhas.append(f"- **Versão do esquema:** {resultado['schema_version']}")
    linhas.append(f"- **Subdomínios:** {len(resultado['subdominios'])}")
    linhas.append(f"- **Hosts ativos:** {len(resultado['hosts_ativos'])}")
    linhas.append(f"- **URLs rastreadas:** {len(resultado['urls'])}")
    linhas.append(f"- **Achados:** {len(resultado['achados'])}")
    linhas.append("")
    linhas.append("## Resumo por severidade")
    linhas.append("")
    for sev, qtd in resultado["resumo_severidade"].items():
        linhas.append(f"- {sev}: {qtd}")
    linhas.append("")
    linhas.append("## Achados")
    linhas.append("")
    if not resultado["achados"]:
        linhas.append("Nenhum achado a partir da severidade mínima configurada.")
    for achado in resultado["achados"]:
        linhas.append(f"### {achado.get('nome') or achado.get('template')}")
        linhas.append(f"- **Severidade:** {achado.get('severidade')}")
        linhas.append(f"- **URL afetada:** {achado.get('url_afetada')}")
        linhas.append(f"- **Template:** {achado.get('template')}")
        linhas.append(f"- **Evidência:** {achado.get('evidencia') or '—'}")
        linhas.append(f"- **Origem:** {achado.get('origem')}")
        linhas.append(f"- **Recomendação:** {achado.get('recomendacao')}")
        linhas.append("")
    linhas.append("## Etapas")
    linhas.append("")
    for etapa in resultado["etapas"]:
        linhas.append(
            f"- {etapa['ferramenta']}: {etapa['status']} "
            f"(saída {etapa.get('codigo_saida')}, {etapa.get('tempo_execucao_s')}s, "
            f"{etapa.get('quantidade_resultados')} resultados)"
            + (f" — {etapa.get('motivo')}" if etapa.get("motivo") else "")
        )
    linhas.append("")
    linhas.append("## Aviso")
    linhas.append("")
    linhas.append(
        "Use apenas em escopos autorizados. Os achados devem ser validados "
        "pela equipe responsável antes de qualquer correção."
    )
    return "\n".join(linhas) + "\n"


def gerar_html(resultado: dict) -> str:
    esc = html.escape
    partes = [
        "<!DOCTYPE html>",
        "<html lang='pt-BR'>",
        "<head><meta charset='utf-8'>",
        f"<title>Relatório PedroNet Recon — {esc(resultado['dominio'])}</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.4rem .6rem;text-align:left}</style>",
        "</head><body>",
        f"<h1>Relatório PedroNet Recon — {esc(resultado['dominio'])}</h1>",
        f"<p>Data de coleta: {esc(resultado['data_coleta'])} | Esquema: {esc(resultado['schema_version'])}</p>",
        "<h2>Resumo por severidade</h2><table><tr><th>Severidade</th><th>Quantidade</th></tr>",
    ]
    for sev, qtd in resultado["resumo_severidade"].items():
        partes.append(f"<tr><td>{esc(sev)}</td><td>{qtd}</td></tr>")
    partes.append("</table><h2>Achados</h2>")
    if not resultado["achados"]:
        partes.append("<p>Nenhum achado a partir da severidade mínima configurada.</p>")
    for achado in resultado["achados"]:
        partes.append(
            f"<h3>{esc(achado.get('nome') or achado.get('template', ''))}</h3>"
        )
        partes.append(
            f"<p>Severidade: {esc(str(achado.get('severidade')))}<br>URL afetada: {esc(str(achado.get('url_afetada')))}<br>Template: {esc(str(achado.get('template')))}<br>Evidência: {esc(str(achado.get('evidencia') or '—'))}<br>Origem: {esc(str(achado.get('origem')))}<br>Recomendação: {esc(str(achado.get('recomendacao')))}</p>"
        )
    partes.append("<h2>Etapas</h2><ul>")
    for etapa in resultado["etapas"]:
        partes.append(
            f"<li>{esc(etapa['ferramenta'])}: {esc(etapa['status'])} — {esc(str(etapa.get('motivo') or ''))}</li>"
        )
    partes.append("</ul></body></html>")
    return "\n".join(partes)


def salvar_relatorios(
    resultado: dict,
    diretorio: str,
    gerar_json=True,
    gerar_md=True,
    gerar_html_flag=True,
) -> dict:
    """Salva relatorio.json, relatorio.md e relatorio.html no diretório indicado."""
    pasta = Path(diretorio)
    pasta.mkdir(parents=True, exist_ok=True)
    salvos = {}
    if gerar_json:
        caminho = pasta / "relatorio.json"
        caminho.write_text(
            json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        salvos["json"] = str(caminho)
    if gerar_md:
        caminho = pasta / "relatorio.md"
        caminho.write_text(gerar_markdown(resultado), encoding="utf-8")
        salvos["markdown"] = str(caminho)
    if gerar_html_flag:
        caminho = pasta / "relatorio.html"
        caminho.write_text(gerar_html(resultado), encoding="utf-8")
        salvos["html"] = str(caminho)
    return salvos
