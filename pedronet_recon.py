#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PedroNet Recon — ferramenta de estudo da PedroNet (tank-pedro).

Orquestra ferramentas públicas de recon em um único fluxo:
  1. subfinder — encontra subdomínios de um domínio.
  2. httpx — verifica quais subdomínios estão ativos (alive).
  3. katana — rastreia (crawl) os endereços ativos e descobre URLs.
  4. nuclei — verifica vulnerabilidades conhecidas com templates públicos.

Os resultados são salvos em JSON.

ATENÇÃO: use somente em alvos autorizados, com autorização por escrito.
Nunca teste sem permissão.

Modo de exemplo (sem nenhuma varredura na rede):
    python pedronet_recon.py --exemplo

Uso real (somente com autorização por escrito):
    python pedronet_recon.py exemplo-inventado.lab
    python pedronet_recon.py exemplo-inventado.lab -o resultado.json
"""

# Importações da biblioteca padrão do Python.
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


# Dados inventados usados apenas no modo --exemplo.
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
            "descricao": "Exemplo inventado: cabecalho de seguranca ausente.",
        }
    ],
}


def verificar_ferramenta(nome):
    """Verifica se uma ferramenta externa está instalada no PATH."""
    caminho = shutil.which(nome)
    if caminho is None:
        print(f"[!] Ferramenta não encontrada: {nome}", file=sys.stderr)
        print("    Veja requirements.txt para instalar as ferramentas.", file=sys.stderr)
        return False
    return True


def executar(comando, descricao):
    """Executa um comando externo e devolve as linhas da saída padrão."""
    print(f"[*] {descricao}: {' '.join(comando)}")
    try:
        processo = subprocess.run(
            comando, capture_output=True, text=True, check=False, timeout=3600
        )
    except FileNotFoundError:
        print(f"[!] Comando não encontrado: {comando[0]}", file=sys.stderr)
        return []
    except subprocess.TimeoutExpired:
        print(f"[!] Tempo esgotado em: {descricao}", file=sys.stderr)
        return []
    if processo.returncode != 0 and processo.stderr:
        print(f"[!] Aviso de {comando[0]}: {processo.stderr.strip()}", file=sys.stderr)
    # Devolve apenas linhas não vazias, sem espaços nas pontas.
    return [linha.strip() for linha in processo.stdout.splitlines() if linha.strip()]


def salvar_json(caminho, dados):
    """Salva o dicionário de resultados em um arquivo JSON."""
    caminho = Path(caminho)
    caminho.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[+] Resultados salvos em: {caminho}")


def modo_exemplo(saida):
    """Executa apenas o modo de exemplo, com dados inventados e sem rede."""
    print("[*] Modo --exemplo: usando apenas dados inventados, sem varredura na rede.")
    salvar_json(saida, DADOS_EXEMPLO)
    print("[+] Exemplo concluído. Subdomínios inventados:", len(DADOS_EXEMPLO["subdominios"]))
    return 0


def executar_recon(dominio, saida):
    """Executa o fluxo completo de recon em um domínio autorizado."""
    # Confere as ferramentas externas antes de começar.
    ferramentas = ["subfinder", "httpx", "katana", "nuclei"]
    faltando = [nome for nome in ferramentas if not verificar_ferramenta(nome)]
    if faltando:
        print(f"[!] Instale as ferramentas que faltam: {', '.join(faltando)}", file=sys.stderr)
        return 1

    # 1) subfinder: encontra subdomínios do domínio informado.
    subdominios = executar(
        ["subfinder", "-d", dominio, "-silent"],
        "subfinder — buscando subdomínios",
    )
    print(f"[+] Subdomínios encontrados: {len(subdominios)}")

    # 2) httpx: verifica quais subdomínios estão ativos.
    ativos = []
    if subdominios:
        entrada = "\n".join(subdominios)
        processo = subprocess.run(
            ["httpx", "-silent"], input=entrada,
            capture_output=True, text=True, check=False, timeout=3600,
        )
        ativos = [linha.strip() for linha in processo.stdout.splitlines() if linha.strip()]
    print(f"[+] Endereços ativos: {len(ativos)}")

    # 3) katana: rastreia os endereços ativos e descobre URLs.
    urls = []
    if ativos:
        entrada = "\n".join(ativos)
        processo = subprocess.run(
            ["katana", "-silent"], input=entrada,
            capture_output=True, text=True, check=False, timeout=3600,
        )
        urls = [linha.strip() for linha in processo.stdout.splitlines() if linha.strip()]
    print(f"[+] URLs descobertas: {len(urls)}")

    # 4) nuclei: verifica vulnerabilidades conhecidas com templates públicos.
    achados = []
    alvos = urls if urls else ativos
    if alvos:
        entrada = "\n".join(alvos)
        processo = subprocess.run(
            ["nuclei", "-silent", "-jsonl"], input=entrada,
            capture_output=True, text=True, check=False, timeout=3600,
        )
        for linha in processo.stdout.splitlines():
            linha = linha.strip()
            if not linha:
                continue
            try:
                achados.append(json.loads(linha))
            except json.JSONDecodeError:
                achados.append({"saida": linha})
    print(f"[+] Achados do nuclei: {len(achados)}")

    # Salva todos os resultados em JSON.
    resultados = {
        "dominio": dominio,
        "modo": "recon",
        "subdominios": subdominios,
        "ativos": ativos,
        "urls": urls,
        "achados": achados,
    }
    salvar_json(saida, resultados)
    return 0


def main():
    """Ponto de entrada da CLI: lê os argumentos e escolhe o modo."""
    parser = argparse.ArgumentParser(
        description="PedroNet Recon: orquestra subfinder, httpx, katana e nuclei. "
        "Use somente em alvos autorizados, com autorização por escrito."
    )
    parser.add_argument("dominio", nargs="?", help="Domínio alvo (somente com autorização por escrito).")
    parser.add_argument("--exemplo", action="store_true", help="Roda apenas com dados inventados, sem varredura na rede.")
    parser.add_argument("-o", "--saida", default="resultado.json", help="Arquivo JSON de saída (padrão: resultado.json).")
    args = parser.parse_args()

    if args.exemplo:
        return modo_exemplo(args.saida)
    if not args.dominio:
        parser.error("informe um domínio ou use --exemplo")
    print("[!] Confirme que você tem autorização por escrito para testar este alvo.")
    return executar_recon(args.dominio, args.saida)


if __name__ == "__main__":
    raise SystemExit(main())
