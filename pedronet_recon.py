#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PedroNet Recon — ferramenta profissional de reconhecimento da PedroNet.

Orquestra ferramentas públicas de reconhecimento em um único fluxo:
1. subfinder — encontra subdomínios de um domínio.
2. httpx — verifica quais subdomínios estão ativos (alive).
3. katana — rastreia (crawl) os endereços ativos e descobre URLs.
4. nuclei — verifica vulnerabilidades conhecidas com templates públicos.

Os resultados são salvos em JSON.

Autorização obrigatória
----------------------
Antes de qualquer ferramenta ser executada, o domínio é verificado em
``autorizacao.py``. Somente domínios presentes na allowlist podem ser
analisados. Qualquer domínio fora da allowlist é recusado imediatamente,
sem nenhuma varredura na rede, e a recusa é registrada em ``execucoes.json``.

Para autorizar um domínio, registre o consentimento com:

    python autorizacao.py --dominio exemplo-inventado.lab \
        --autorizador "Nome do responsável" \
        --escopo "Reconhecimento de subdomínios e verificação de ativos"

ATENÇÃO: use somente em alvos autorizados, com autorização por escrito.
Nunca execute sem permissão.

Uso:
    python pedronet_recon.py --exemplo
    python pedronet_recon.py exemplo-inventado.lab
    python pedronet_recon.py exemplo-inventado.lab -o resultado.json
"""

# Importações da biblioteca padrão do Python.
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Garante que o módulo de autorização seja encontrado quando o script é
# executado a partir de outro diretório.
DIRETORIO_BASE = Path(__file__).resolve().parent
if str(DIRETORIO_BASE) not in sys.path:
    sys.path.insert(0, str(DIRETORIO_BASE))

import autorizacao  # noqa: E402

# Arquivos de controle gerados por este script.
ARQUIVO_EXECUCOES = DIRETORIO_BASE / "execucoes.json"
ARQUIVO_TRAVAMENTO = DIRETORIO_BASE / ".pedronet_recon.lock"

# Limites de execução.
MAX_EXECUCOES_SIMULTANEAS = 1
TEMPO_LIMITE_PADRAO_SEGUNDOS = 300
TEMPO_LIMITE_POR_FERRAMENTA = {
    "subfinder": 300,
    "httpx": 300,
    "katana": 600,
    "nuclei": 900,
}

# Dados de referência usados apenas no modo --exemplo.
# Não correspondem a nenhum sistema real e não fazem varredura na rede.
DADOS_EXEMPLO = {
    "dominio": "exemplo-inventado.lab",
    "modo": "exemplo",
    "subdominios": [
        "www.exemplo-inventado.lab",
        "api.exemplo-inventado.lab",
        "blog.exemplo-inventado.lab",
    ],
    "ativos": [
        "https://www.exemplo-inventado.lab",
        "https://api.exemplo-inventado.lab",
    ],
    "urls": [
        "https://www.exemplo-inventado.lab/",
        "https://www.exemplo-inventado.lab/sobre",
        "https://api.exemplo-inventado.lab/v1/status",
    ],
    "achados": [
        {
            "template": "http/headers-inventado",
            "severidade": "info",
            "alvo": "https://www.exemplo-inventado.lab/",
            "descricao": "Exemplo de referência: cabeçalho de segurança ausente.",
        }
    ],
}


def _agora_iso():
    """Retorna a data e a hora atuais em ISO 8601 (UTC)."""
    return datetime.now(timezone.utc).isoformat()


def registrar_execucao(dominio, ferramentas_utilizadas, resultado, detalhes=None):
    """Registra uma execução em ``execucoes.json``.

    Cada registro contém data, domínio, ferramentas utilizadas e resultado.
    O arquivo é uma lista JSON; registros anteriores são preservados.
    """
    registro = {
        "data": _agora_iso(),
        "dominio": dominio,
        "ferramentas_utilizadas": list(ferramentas_utilizadas),
        "resultado": resultado,
        "detalhes": detalhes or {},
    }
    registros = []
    if ARQUIVO_EXECUCOES.exists():
        try:
            registros = json.loads(ARQUIVO_EXECUCOES.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            registros = []
    if not isinstance(registros, list):
        registros = []
    registros.append(registro)
    ARQUIVO_EXECUCOES.write_text(
        json.dumps(registros, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return registro


def adquirir_travamento():
    """Adquire o travamento de execução exclusiva.

    Garante no máximo ``MAX_EXECUCOES_SIMULTANEAS`` execução por vez.
    Retorna o descritor do arquivo de travamento ou levanta
    ``RuntimeError`` quando já existe uma execução em andamento.
    """
    try:
        descritor = os.open(
            ARQUIVO_TRAVAMENTO, os.O_CREAT | os.O_EXCL | os.O_WRONLY
        )
    except FileExistsError:
        raise RuntimeError(
            "Já existe uma execução em andamento. "
            "Aguarde a conclusão antes de iniciar outra."
        ) from None
    os.write(descritor, f"{_agora_iso()}\n".encode("utf-8"))
    return descritor


def liberar_travamento(descritor):
    """Libera o travamento de execução exclusiva."""
    try:
        os.close(descritor)
    finally:
        try:
            ARQUIVO_TRAVAMENTO.unlink()
        except FileNotFoundError:
            pass


def verificar_ferramenta(nome):
    """Verifica se uma ferramenta externa está instalada no PATH."""
    return shutil.which(nome) is not None


def executar_ferramenta(nome, comando, tempo_limite=None):
    """Executa uma ferramenta externa com tempo limite por ferramenta.

    Retorna a saída como lista de linhas. Se a ferramenta não estiver
    instalada, retorna uma lista vazia e informa o fato. Se o tempo
    limite for atingido, a execução é interrompida e o fato é informado.
    """
    if not verificar_ferramenta(nome):
        print(f"[!] Ferramenta '{nome}' não encontrada. Pulando etapa.")
        return []
    limite = tempo_limite or TEMPO_LIMITE_POR_FERRAMENTA.get(
        nome, TEMPO_LIMITE_PADRAO_SEGUNDOS
    )
    print(f"[*] Executando {nome} (tempo limite: {limite}s)...")
    try:
        processo = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=limite,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"[!] Tempo limite de {limite}s atingido para '{nome}'. Etapa interrompida.")
        return []
    if processo.returncode != 0:
        print(f"[!] '{nome}' retornou código {processo.returncode}.")
    return processo.stdout.splitlines()


def obter_subdominios(dominio):
    """Encontra subdomínios com o subfinder."""
    return executar_ferramenta("subfinder", ["subfinder", "-d", dominio, "-silent"])


def verificar_ativos(subdominios):
    """Verifica quais subdomínios estão ativos com o httpx."""
    if not subdominios:
        return []
    entrada = "\n".join(subdominios)
    if not verificar_ferramenta("httpx"):
        print("[!] Ferramenta 'httpx' não encontrada. Pulando etapa.")
        return []
    print("[*] Executando httpx (tempo limite: 300s)...")
    try:
        processo = subprocess.run(
            ["httpx", "-silent"],
            input=entrada,
            capture_output=True,
            text=True,
            timeout=TEMPO_LIMITE_POR_FERRAMENTA["httpx"],
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("[!] Tempo limite de 300s atingido para 'httpx'. Etapa interrompida.")
        return []
    return processo.stdout.splitlines()


def rastrear_urls(ativos):
    """Rastreia os endereços ativos com o katana."""
    urls = []
    for alvo in ativos:
        urls.extend(
            executar_ferramenta("katana", ["katana", "-u", alvo, "-silent"])
        )
    return urls


def verificar_vulnerabilidades(ativos):
    """Verifica vulnerabilidades conhecidas com o nuclei."""
    achados = []
    for alvo in ativos:
        saida = executar_ferramenta("nuclei", ["nuclei", "-u", alvo, "-silent"])
        for linha in saida:
            achados.append({"alvo": alvo, "achado": linha})
    return achados


def principal():
    """Ponto de entrada do PedroNet Recon."""
    parser = argparse.ArgumentParser(
        description="PedroNet Recon — reconhecimento profissional com autorização prévia."
    )
    parser.add_argument("dominio", nargs="?", help="Domínio alvo autorizado")
    parser.add_argument(
        "-o", "--saida", default="resultado.json", help="Arquivo JSON de saída"
    )
    parser.add_argument(
        "--exemplo",
        action="store_true",
        help="Mostra o formato de saída com dados de referência, sem varredura na rede",
    )
    args = parser.parse_args()

    # Modo de referência: usa o domínio de referência, que está na allowlist.
    if args.exemplo:
        dominio = DADOS_EXEMPLO["dominio"]
        autorizacao.verificar_autorizacao(dominio)
        Path(args.saida).write_text(
            json.dumps(DADOS_EXEMPLO, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        registrar_execucao(dominio, ["modo-exemplo"], "concluido")
        print(f"[*] Saída de referência salva em {args.saida}")
        return 0

    if not args.dominio:
        parser.error("informe um domínio ou use --exemplo")

    dominio = autorizacao.normalizar_dominio(args.dominio)

    # 1º PASSO — VERIFICAÇÃO DE AUTORIZAÇÃO (antes de qualquer ferramenta).
    # Domínios fora da allowlist são recusados aqui, antes de qualquer
    # varredura na rede, e a recusa é registrada.
    try:
        autorizacao.verificar_autorizacao(dominio)
    except PermissionError as erro:
        print(f"[!] Execução recusada: {erro}")
        registrar_execucao(
            dominio, [], "recusado", {"motivo": str(erro)}
        )
        return 1
    print(f"[*] Domínio autorizado: {dominio}")

    # 2º PASSO — LIMITE DE EXECUÇÃO: no máximo 1 execução por vez.
    try:
        travamento = adquirir_travamento()
    except RuntimeError as erro:
        print(f"[!] Execução recusada: {erro}")
        registrar_execucao(
            dominio, [], "recusado", {"motivo": str(erro)}
        )
        return 1

    ferramentas_utilizadas = []
    try:
        subdominios = obter_subdominios(dominio)
        ferramentas_utilizadas.append("subfinder")
        print(f"[*] Subdomínios encontrados: {len(subdominios)}")

        ativos = verificar_ativos(subdominios)
        ferramentas_utilizadas.append("httpx")
        print(f"[*] Ativos: {len(ativos)}")

        urls = rastrear_urls(ativos)
        ferramentas_utilizadas.append("katana")
        print(f"[*] URLs encontradas: {len(urls)}")

        achados = verificar_vulnerabilidades(ativos)
        ferramentas_utilizadas.append("nuclei")
        print(f"[*] Achados: {len(achados)}")

        resultado = {
            "data": _agora_iso(),
            "dominio": dominio,
            "subdominios": subdominios,
            "ativos": ativos,
            "urls": urls,
            "achados": achados,
        }
        Path(args.saida).write_text(
            json.dumps(resultado, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[*] Resultado salvo em {args.saida}")
        registrar_execucao(dominio, ferramentas_utilizadas, "concluido")
        return 0
    except Exception as erro:  # Registra falhas inesperadas no log.
        registrar_execucao(
            dominio, ferramentas_utilizadas, "erro", {"motivo": str(erro)}
        )
        raise
    finally:
        liberar_travamento(travamento)


if __name__ == "__main__":
    sys.exit(principal())
