"""Carregamento e validação da configuração do PedroNet Recon.

Aceita YAML (quando PyYAML está instalado) e JSON. Sem PyYAML,
arquivos YAML simples no formato dos exemplos são lidos por um
interpretador mínimo; JSON funciona sempre, sem dependências.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = "2.0.0"
SEVERIDADES = ("info", "low", "medium", "high", "critical")
FERRAMENTAS = ("subfinder", "httpx", "katana", "nuclei")


@dataclass
class Config:
    """Configuração efetiva de uma execução."""

    schema_version: str = SCHEMA_VERSION
    etapas: dict = field(default_factory=lambda: {n: True for n in FERRAMENTAS})
    timeouts: dict = field(
        default_factory=lambda: {
            "subfinder": 300,
            "httpx": 120,
            "katana": 600,
            "nuclei": 900,
            "padrao": 120,
        }
    )
    threads: int = 10
    max_requisicoes_por_minuto: int = 120
    max_urls_por_alvo: int = 500
    escopo_permitido: list = field(default_factory=list)
    profundidade_rastreamento: int = 3
    severidade_minima: str = "low"
    diretorio_saida: str = "resultados"
    gerar_json: bool = True
    gerar_markdown: bool = True
    gerar_html: bool = True
    confirmar_antes_de_executar: bool = True
    modo_offline: bool = False
    max_caracteres_stderr: int = 2000

    def timeout(self, ferramenta: str) -> int:
        return int(self.timeouts.get(ferramenta, self.timeouts.get("padrao", 120)))

    def etapa_ativa(self, ferramenta: str) -> bool:
        return bool(self.etapas.get(ferramenta, False))

    def validar(self) -> list:
        """Retorna a lista de problemas de configuração (vazia quando válida)."""
        erros = []
        if self.threads < 1 or self.threads > 100:
            erros.append("threads deve estar entre 1 e 100.")
        if self.profundidade_rastreamento < 0 or self.profundidade_rastreamento > 10:
            erros.append("profundidade_rastreamento deve estar entre 0 e 10.")
        if self.severidade_minima not in SEVERIDADES:
            erros.append(f"severidade_minima inválida: {self.severidade_minima!r}.")
        if self.max_requisicoes_por_minuto < 1:
            erros.append("max_requisicoes_por_minuto deve ser maior que zero.")
        for nome, valor in self.timeouts.items():
            if int(valor) <= 0:
                erros.append(f"timeout de {nome} deve ser maior que zero.")
        return erros


def _interpretar_yaml_simples(texto: str) -> dict:
    """Interpretador mínimo para o YAML dos arquivos de exemplo.

    Suporta mapas aninhados por indentação, listas com "- " e os
    escalares true/false/números/strings entre aspas ou não.
    """
    raiz: dict = {}
    pilha = [(-1, raiz)]
    for linha in texto.splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        indent = len(linha) - len(linha.lstrip())
        conteudo = linha.strip()
        while pilha and indent <= pilha[-1][0]:
            pilha.pop()
        pai = pilha[-1][1]
        if conteudo.startswith("- "):
            valor = _escalar(conteudo[2:].strip())
            if isinstance(pai, list):
                pai.append(valor)
            continue
        if ":" not in conteudo:
            continue
        chave, _, resto = conteudo.partition(":")
        chave = chave.strip()
        resto = resto.strip()
        if resto == "":
            novo: object = {}
            if isinstance(pai, dict):
                pai[chave] = novo
                pilha.append((indent, novo))
        else:
            if isinstance(pai, dict):
                pai[chave] = _escalar(resto)
    return _corrigir_listas(texto, raiz)


def _corrigir_listas(texto: str, dados: dict) -> dict:
    linhas = [
        l for l in texto.splitlines() if l.strip() and not l.lstrip().startswith("#")
    ]
    for i, linha in enumerate(linhas):
        if linha.rstrip().endswith(":") and ":" in linha:
            chave = linha.strip()[:-1]
            itens = []
            for proxima in linhas[i + 1 :]:
                if proxima.strip().startswith("- "):
                    itens.append(_escalar(proxima.strip()[2:].strip()))
                else:
                    break
            if itens and chave in dados and dados[chave] == {}:
                dados[chave] = itens
    return dados


def _escalar(valor: str):
    if valor in ("true", "True"):
        return True
    if valor in ("false", "False"):
        return False
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
        return valor[1:-1]
    try:
        return int(valor)
    except ValueError:
        pass
    try:
        return float(valor)
    except ValueError:
        return valor


def _mesclar(dados: dict) -> Config:
    cfg = Config()
    if not isinstance(dados, dict):
        return cfg
    cfg.schema_version = str(dados.get("schema_version", SCHEMA_VERSION))
    if isinstance(dados.get("etapas"), dict):
        cfg.etapas.update(
            {k: bool(v) for k, v in dados["etapas"].items() if k in FERRAMENTAS}
        )
    if isinstance(dados.get("timeouts"), dict):
        cfg.timeouts.update({k: int(v) for k, v in dados["timeouts"].items()})
    for campo in (
        "threads",
        "max_requisicoes_por_minuto",
        "max_urls_por_alvo",
        "profundidade_rastreamento",
    ):
        if campo in dados:
            setattr(cfg, campo, int(dados[campo]))
    if isinstance(dados.get("escopo_permitido"), list):
        cfg.escopo_permitido = [
            str(d).strip().lower() for d in dados["escopo_permitido"]
        ]
    if dados.get("severidade_minima") in SEVERIDADES:
        cfg.severidade_minima = str(dados["severidade_minima"])
    saida = dados.get("saida") or {}
    if isinstance(saida, dict):
        cfg.diretorio_saida = str(saida.get("diretorio", cfg.diretorio_saida))
        cfg.gerar_json = bool(saida.get("gerar_json", True))
        cfg.gerar_markdown = bool(saida.get("gerar_markdown", True))
        cfg.gerar_html = bool(saida.get("gerar_html", True))
    seguranca = dados.get("seguranca") or {}
    if isinstance(seguranca, dict):
        cfg.confirmar_antes_de_executar = bool(
            seguranca.get("confirmar_antes_de_executar", True)
        )
        cfg.modo_offline = bool(seguranca.get("modo_offline", False))
        cfg.max_caracteres_stderr = int(seguranca.get("max_caracteres_stderr", 2000))
    return cfg


def carregar_config(caminho: str | Path | None) -> Config:
    """Carrega a configuração de um arquivo YAML ou JSON."""
    if caminho is None:
        return Config()
    arquivo = Path(caminho)
    if not arquivo.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {caminho}")
    texto = arquivo.read_text(encoding="utf-8")
    if arquivo.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore

            dados = yaml.safe_load(texto) or {}
        except ImportError:
            dados = _interpretar_yaml_simples(texto)
    else:
        dados = json.loads(texto)
    return _mesclar(dados)


def config_padrao() -> Config:
    return Config()
