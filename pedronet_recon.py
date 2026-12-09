#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PedroNet Recon — ferramenta profissional de reconhecimento da PedroNet.

Orquestrador modular. Carrega a configuração (config.yaml ou
config.json), verifica a autorização em ``autorizacao.py`` e executa,
em ordem, os módulos de descoberta, validação, rastreamento, análise
e relatórios. Cada ferramenta registra status, código de saída, tempo
de execução, stderr e quantidade de resultados próprios; se uma etapa
falha, as demais continuam e o motivo fica no relatório final.

Uso:
    python pedronet_recon.py --exemplo
    python pedronet_recon.py lab.pedronet.local
    python pedronet_recon.py --dominio lab.pedronet.local --config config.yaml
    python pedronet_recon.py lab.pedronet.local --dry-run
    python pedronet_recon.py lab.pedronet.local --offline --sem-confirmacao

ATENÇÃO: use somente em alvos autorizados, com autorização por escrito.
Nunca execute sem permissão. Nenhum dado sensível é impresso ou gravado.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DIRETORIO_BASE = Path(__file__).resolve().parent
if str(DIRETORIO_BASE) not in sys.path:
    sys.path.insert(0, str(DIRETORIO_BASE))

import autorizacao  # noqa: E402
from modules.analysis import analisar_com_nuclei  # noqa: E402
from modules.config import SCHEMA_VERSION, carregar_config  # noqa: E402
from modules.crawling import rastrear_urls  # noqa: E402
from modules.discovery import descobrir_subdominios, validar_hosts_ativos  # noqa: E402
from modules.reports import montar_resultado, salvar_relatorios  # noqa: E402
from modules.runner import ResultadoEtapa  # noqa: E402
from modules.validation import dominio_no_escopo, validar_dominio  # noqa: E402

ARQUIVO_EXECUCOES = DIRETORIO_BASE / "execucoes.json"
ARQUIVO_TRAVAMENTO = DIRETORIO_BASE / ".pedronet_recon.lock"
MAX_EXECUCOES_SIMULTANEAS = 1


def carregar_execucoes() -> list:
    if ARQUIVO_EXECUCOES.exists():
        try:
            return json.loads(ARQUIVO_EXECUCOES.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
    return []


def registrar_execucao(registro: dict) -> None:
    execucoes = carregar_execucoes()
    execucoes.append(registro)
    ARQUIVO_EXECUCOES.write_text(
        json.dumps(execucoes, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def adquirir_travamento() -> bool:
    try:
        ARQUIVO_TRAVAMENTO.touch(exist_ok=False)
        return True
    except FileExistsError:
        return False


def liberar_travamento() -> None:
    try:
        ARQUIVO_TRAVAMENTO.unlink()
    except FileNotFoundError:
        pass


def confirmar_execucao(dominio: str, config) -> bool:
    etapas = [
        n for n in ("subfinder", "httpx", "katana", "nuclei") if config.etapa_ativa(n)
    ]
    print(f"Alvo: {dominio}")
    print(f"Etapas ativas: {', '.join(etapas) or 'nenhuma'}")
    print(
        f"Threads: {config.threads} | Limite: {config.max_requisicoes_por_minuto} req/min"
    )
    print(f"Profundidade de rastreamento: {config.profundidade_rastreamento}")
    print(f"Severidade mínima: {config.severidade_minima}")
    resposta = input(
        "Confirme a execução neste alvo autorizado (digite CONFIRMAR): "
    ).strip()
    return resposta == "CONFIRMAR"


def mostrar_dry_run(dominio: str, config, apenas: str | None) -> None:
    print(f"[dry-run] Nenhuma ferramenta será executada. Alvo: {dominio}")
    for nome in ("subfinder", "httpx", "katana", "nuclei"):
        if apenas and nome != apenas:
            continue
        estado = "ativa" if config.etapa_ativa(nome) else "desabilitada"
        print(f"[dry-run] {nome}: {estado} (timeout {config.timeout(nome)}s)")
    print(f"[dry-run] Saída: {config.diretorio_saida}/relatorio.{{json,md,html}}")


def executar(dominio: str, config, apenas: str | None, offline: bool) -> dict:
    etapas: list = []
    subdominios, hosts, urls, achados = [], [], [], []
    if (not apenas or apenas == "subfinder") and config.etapa_ativa("subfinder"):
        subdominios, etapa = descobrir_subdominios(dominio, config, offline=offline)
        etapas.append(etapa)
    elif apenas == "subfinder":
        etapas.append(
            ResultadoEtapa(
                "subfinder",
                "desabilitado",
                None,
                0.0,
                "",
                0,
                "Etapa desabilitada na configuração.",
            )
        )
    if (not apenas or apenas == "httpx") and subdominios:
        hosts, etapa = validar_hosts_ativos(subdominios, config, offline=offline)
        etapas.append(etapa)
    if (not apenas or apenas == "katana") and hosts:
        urls, etapa = rastrear_urls(hosts, config, offline=offline)
        etapas.append(etapa)
    if (not apenas or apenas == "nuclei") and (urls or hosts):
        achados, etapa = analisar_com_nuclei(urls or hosts, config, offline=offline)
        etapas.append(etapa)
    return montar_resultado(dominio, subdominios, hosts, urls, achados, etapas)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="PedroNet Recon — reconhecimento autorizado e modular."
    )
    parser.add_argument(
        "dominio_posicional", nargs="?", help="Domínio autorizado a analisar."
    )
    parser.add_argument(
        "--dominio", dest="dominio", default=None, help="Domínio autorizado a analisar."
    )
    parser.add_argument(
        "--config", default=None, help="Arquivo config.yaml ou config.json."
    )
    parser.add_argument(
        "--saida", "-o", default=None, help="Diretório de saída dos relatórios."
    )
    parser.add_argument(
        "--apenas", choices=["subfinder", "httpx", "katana", "nuclei"], default=None
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra o plano sem executar ferramentas.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Modo totalmente offline: nenhuma ferramenta externa é executada.",
    )
    parser.add_argument(
        "--sem-confirmacao", action="store_true", help="Pula a confirmação manual."
    )
    parser.add_argument(
        "--exemplo", action="store_true", help="Mostra um exemplo de uso."
    )
    args = parser.parse_args()
    if args.exemplo:
        print(
            "Exemplo: python pedronet_recon.py lab.pedronet.local --config config.example.yaml"
        )
        return 0
    dominio = (args.dominio or args.dominio_posicional or "").strip().lower()
    if not dominio:
        parser.error("informe o domínio autorizado (posicional ou --dominio).")
    if not validar_dominio(dominio):
        print(f"Domínio inválido: {dominio}", file=sys.stderr)
        return 2
    try:
        config = carregar_config(args.config)
    except (FileNotFoundError, ValueError, OSError) as erro:
        print(f"Configuração inválida: {erro}", file=sys.stderr)
        return 2
    erros_config = config.validar()
    if erros_config:
        print("Configuração inválida: " + "; ".join(erros_config), file=sys.stderr)
        return 2
    if args.offline:
        config.modo_offline = True
    if args.saida:
        config.diretorio_saida = args.saida
    if args.dry_run:
        mostrar_dry_run(dominio, config, args.apenas)
        return 0
    if config.escopo_permitido and not dominio_no_escopo(
        dominio, config.escopo_permitido
    ):
        print(f"Domínio fora do escopo da configuração: {dominio}", file=sys.stderr)
        return 2
    autorizado, motivo = autorizacao.verificar_autorizacao(dominio)
    if not autorizado:
        registrar_execucao(
            {
                "data": datetime.now(timezone.utc).isoformat(),
                "dominio": dominio,
                "status": "recusado",
                "motivo": motivo,
                "schema_version": SCHEMA_VERSION,
            }
        )
        print(f"Execução recusada: {motivo}", file=sys.stderr)
        return 2
    if (
        config.confirmar_antes_de_executar
        and not args.sem_confirmacao
        and not config.modo_offline
    ):
        if not confirmar_execucao(dominio, config):
            print("Execução cancelada pelo operador.")
            return 0
    if not adquirir_travamento():
        print("Já existe uma execução em andamento.", file=sys.stderr)
        return 2
    try:
        resultado = executar(dominio, config, args.apenas, offline=config.modo_offline)
    finally:
        liberar_travamento()
    salvos = salvar_relatorios(
        resultado,
        config.diretorio_saida,
        config.gerar_json,
        config.gerar_markdown,
        config.gerar_html,
    )
    registrar_execucao(
        {
            "data": resultado["data_coleta"],
            "dominio": dominio,
            "status": "concluido",
            "subdominios": len(resultado["subdominios"]),
            "achados": len(resultado["achados"]),
            "etapas": resultado["etapas"],
            "schema_version": SCHEMA_VERSION,
        }
    )
    print(f"Relatórios gerados em: {config.diretorio_saida}")
    for tipo, caminho in salvos.items():
        print(f"  {tipo}: {caminho}")
    for etapa in resultado["etapas"]:
        linha = f"  {etapa['ferramenta']}: {etapa['status']} ({etapa['quantidade_resultados']} resultados)"
        if etapa.get("motivo"):
            linha += f" — {etapa['motivo']}"
        print(linha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
