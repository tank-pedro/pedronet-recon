"""Execução de cada ferramenta com status, tempo e stderr próprios.

Uma falha em uma etapa nunca interrompe as demais: o motivo é
registrado no status da etapa e reproduzido no relatório final,
em vez de devolver uma lista vazia sem explicação.
"""

from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass, field


@dataclass
class ResultadoEtapa:
    ferramenta: str
    status: str  # ok | erro | nao_encontrado | desabilitado | pulado_offline | timeout
    codigo_saida: int | None = None
    tempo_execucao_s: float = 0.0
    stderr: str = ""
    quantidade_resultados: int = 0
    motivo: str = ""
    comando: list = field(default_factory=list)

    def para_dict(self) -> dict:
        return {
            "ferramenta": self.ferramenta,
            "status": self.status,
            "codigo_saida": self.codigo_saida,
            "tempo_execucao_s": round(self.tempo_execucao_s, 2),
            "stderr": self.stderr,
            "quantidade_resultados": self.quantidade_resultados,
            "motivo": self.motivo,
        }


def _limpar_stderr(stderr: str, limite: int) -> str:
    """Limita o stderr registrado e remove linhas que pareçam credenciais."""
    texto = (stderr or "").strip()
    linhas = [
        l
        for l in texto.splitlines()
        if "token" not in l.lower() and "password" not in l.lower()
    ]
    texto = "\n".join(linhas)
    return texto[:limite]


def executar_ferramenta(
    ferramenta: str,
    comando: list,
    timeout: int,
    entrada: str | None = None,
    offline: bool = False,
    limite_stderr: int = 2000,
) -> tuple[ResultadoEtapa, str]:
    """Executa um comando e devolve (status da etapa, saída stdout)."""
    inicio = time.monotonic()
    if offline:
        return ResultadoEtapa(
            ferramenta,
            "pulado_offline",
            None,
            0.0,
            "",
            0,
            "Modo offline: nenhuma ferramenta externa foi executada.",
        ), ""
    if not comando or not shutil.which(comando[0]):
        return ResultadoEtapa(
            ferramenta,
            "nao_encontrado",
            None,
            time.monotonic() - inicio,
            "",
            0,
            f"Ferramenta {comando[0] if comando else ferramenta} não encontrada no PATH.",
        ), ""
    try:
        processo = subprocess.run(
            comando,
            input=entrada,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ResultadoEtapa(
            ferramenta,
            "timeout",
            None,
            time.monotonic() - inicio,
            "",
            0,
            f"Tempo limite de {timeout}s excedido.",
        ), ""
    except OSError as erro:
        return ResultadoEtapa(
            ferramenta, "erro", None, time.monotonic() - inicio, "", 0, str(erro)
        ), ""
    duracao = time.monotonic() - inicio
    stdout = processo.stdout or ""
    if processo.returncode != 0:
        return ResultadoEtapa(
            ferramenta,
            "erro",
            processo.returncode,
            duracao,
            _limpar_stderr(processo.stderr, limite_stderr),
            0,
            f"Código de saída {processo.returncode}.",
        ), stdout
    return ResultadoEtapa(
        ferramenta,
        "ok",
        processo.returncode,
        duracao,
        _limpar_stderr(processo.stderr, limite_stderr),
        0,
        "",
    ), stdout
