#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Autorização — PedroNet Recon.

Módulo de controle de autorização do PedroNet Recon.

Toda execução passa por aqui antes de qualquer ferramenta ser acionada:

1. **Allowlist** — somente os domínios listados em ``DOMINIOS_AUTORIZADOS``
   podem ser analisados. Qualquer outro domínio é recusado.
2. **Registro de consentimento** — cada autorização concedida é registrada
   em ``autorizacoes.json`` com domínio, data, autorizador e escopo.
3. **Verificação** — ``verificar_autorizacao()`` é chamada em primeiro lugar
   por ``pedronet_recon.py`` e interrompe a execução quando o domínio não
   está autorizado.

Como autorizar um domínio
--------------------------
1. Confirme que existe autorização por escrito do responsável pelo domínio.
2. Adicione o domínio a ``DOMINIOS_AUTORIZADOS``.
3. Registre o consentimento:

       python autorizacao.py --dominio exemplo.com \
           --autorizador "Nome do responsável" \
           --escopo "Reconhecimento de subdomínios e verificação de ativos"

Como verificar um domínio
--------------------------

    python autorizacao.py --verificar exemplo.com

Nunca analise um domínio sem autorização por escrito do responsável.
"""

# Importações da biblioteca padrão do Python.
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Arquivo de registro de consentimento (criado ao lado deste módulo).
ARQUIVO_AUTORIZACOES = Path(__file__).resolve().parent / "autorizacoes.json"

# ---------------------------------------------------------------------------
# ALLOWLIST DE DOMÍNIOS AUTORIZADOS
# ---------------------------------------------------------------------------
# DOMÍNIO DE EXEMPLO — MARCADO DE FORMA EXPLÍCITA
# ---------------------------------------------------------------------------
# "exemplo-inventado.lab" é apenas um domínio de exemplo, de propriedade do
# próprio usuário, usado como referência inicial. Ele não corresponde a
# nenhum sistema real de terceiros.
#
# Substitua-o pelo seu próprio domínio autorizado e remova este exemplo
# antes de qualquer uso em ambiente real. Nunca adicione domínios de
# terceiros sem autorização por escrito do responsável.
# ---------------------------------------------------------------------------
DOMINIOS_AUTORIZADOS = {
    "exemplo-inventado.lab",  # DOMÍNIO DE EXEMPLO DO PRÓPRIO USUÁRIO
}


def _agora_iso():
    """Retorna a data e a hora atuais em ISO 8601 (UTC)."""
    return datetime.now(timezone.utc).isoformat()


def normalizar_dominio(dominio):
    """Normaliza um domínio para comparação com a allowlist.

    Remove espaços, esquema (``http://`` / ``https://``), caminho,
    prefixo ``www.`` e converte para minúsculas.
    """
    if not dominio or not str(dominio).strip():
        raise ValueError("Informe um domínio.")
    valor = str(dominio).strip().lower()
    for esquema in ("https://", "http://"):
        if valor.startswith(esquema):
            valor = valor[len(esquema) :]
            break
    valor = valor.split("/", 1)[0].split(":", 1)[0]
    if valor.startswith("www."):
        valor = valor[4:]
    valor = valor.rstrip(".")
    if not valor:
        raise ValueError("Informe um domínio válido.")
    return valor


def listar_dominios_autorizados():
    """Retorna a lista ordenada dos domínios da allowlist."""
    return sorted(DOMINIOS_AUTORIZADOS)


def dominio_autorizado(dominio):
    """Retorna ``True`` quando o domínio está na allowlist."""
    try:
        return normalizar_dominio(dominio) in DOMINIOS_AUTORIZADOS
    except ValueError:
        return False


def verificar_autorizacao(dominio):
    """Verifica se um domínio está autorizado antes de qualquer ferramenta.

    Retorna ``True`` quando o domínio está na allowlist. Levanta
    ``PermissionError`` quando não está — neste caso, nenhuma ferramenta
    pode ser executada.
    """
    normalizado = normalizar_dominio(dominio)
    if normalizado not in DOMINIOS_AUTORIZADOS:
        raise PermissionError(
            f"Domínio '{normalizado}' não está na allowlist de domínios "
            "autorizados. A execução foi recusada antes de qualquer "
            "ferramenta. Registre o consentimento e adicione o domínio "
            "à allowlist somente com autorização por escrito do responsável."
        )
    return True


def carregar_autorizacoes(arquivo=None):
    """Carrega os registros de consentimento de ``autorizacoes.json``."""
    caminho = Path(arquivo) if arquivo else ARQUIVO_AUTORIZACOES
    if not caminho.exists():
        return []
    try:
        registros = json.loads(caminho.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    return registros if isinstance(registros, list) else []


def registrar_consentimento(dominio, autorizador, escopo, arquivo=None):
    """Registra o consentimento de um domínio em ``autorizacoes.json``.

    Registra domínio, data, autorizador e escopo. O domínio precisa já
    estar na allowlist; o registro documenta a autorização concedida e
    não a substitui.
    """
    if not autorizador or not str(autorizador).strip():
        raise ValueError("Informe o autorizador (responsável pelo domínio).")
    if not escopo or not str(escopo).strip():
        raise ValueError("Informe o escopo autorizado.")
    normalizado = normalizar_dominio(dominio)
    if normalizado not in DOMINIOS_AUTORIZADOS:
        raise ValueError(
            f"Domínio '{normalizado}' não está na allowlist. Adicione-o a "
            "DOMINIOS_AUTORIZADOS somente com autorização por escrito "
            "do responsável e, em seguida, registre o consentimento."
        )
    caminho = Path(arquivo) if arquivo else ARQUIVO_AUTORIZACOES
    registro = {
        "data": _agora_iso(),
        "dominio": normalizado,
        "autorizador": str(autorizador).strip(),
        "escopo": str(escopo).strip(),
    }
    registros = carregar_autorizacoes(caminho)
    registros.append(registro)
    caminho.write_text(
        json.dumps(registros, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return registro


def principal():
    """Interface de linha de comando do módulo de autorização."""
    parser = argparse.ArgumentParser(
        description="Autorização do PedroNet Recon — allowlist e registro de consentimento."
    )
    parser.add_argument("--dominio", help="Domínio a registrar")
    parser.add_argument("--autorizador", help="Responsável que autorizou")
    parser.add_argument("--escopo", help="Escopo autorizado")
    parser.add_argument("--verificar", help="Domínio a verificar na allowlist")
    parser.add_argument(
        "--listar", action="store_true", help="Lista os domínios autorizados"
    )
    args = parser.parse_args()

    if args.listar:
        print("Domínios autorizados:")
        for item in listar_dominios_autorizados():
            print(f"  - {item}")
        return 0

    if args.verificar:
        try:
            verificar_autorizacao(args.verificar)
        except (PermissionError, ValueError) as erro:
            print(f"Não autorizado: {erro}")
            return 1
        print(f"Domínio autorizado: {normalizar_dominio(args.verificar)}")
        return 0

    if args.dominio:
        if not args.autorizador or not args.escopo:
            parser.error(
                "--autorizador e --escopo são obrigatórios para registrar o consentimento"
            )
        try:
            registro = registrar_consentimento(
                args.dominio, args.autorizador, args.escopo
            )
        except ValueError as erro:
            print(f"Não foi possível registrar: {erro}")
            return 1
        print(f"Consentimento registrado: {registro['dominio']} ({registro['data']})")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(principal())
