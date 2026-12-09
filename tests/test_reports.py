"""Testes unitários de geração de relatórios JSON, Markdown e HTML."""

import json
import tempfile
import unittest
from pathlib import Path

from modules.config import carregar_config
from modules.reports import (
    gerar_html,
    gerar_markdown,
    montar_resultado,
    salvar_relatorios,
)
from modules.runner import ResultadoEtapa


def resultado_exemplo():
    etapas = [
        ResultadoEtapa("subfinder", "ok", 0, 1.5, "", 2, ""),
        ResultadoEtapa(
            "nuclei", "erro", 1, 0.5, "falha de rede", 0, "Código de saída 1."
        ),
    ]
    achados = [
        {
            "template": "http/missing-header",
            "nome": "Cabeçalho ausente",
            "severidade": "medium",
            "url_afetada": "https://lab.pedronet.local/",
            "evidencia": "X-Frame-Options ausente",
            "descricao": "d",
            "referencias": [],
            "origem": "nuclei",
            "recomendacao": "Corrigir.",
        }
    ]
    return montar_resultado(
        "lab.pedronet.local",
        [{"dominio": "app.lab.pedronet.local", "origem": "subfinder"}],
        [{"url": "https://app.lab.pedronet.local/", "origem": "httpx"}],
        [{"url": "https://app.lab.pedronet.local/", "origem": "katana"}],
        achados,
        etapas,
        data_coleta="2026-12-09T11:00:00+00:00",
    )


class TestMontarResultado(unittest.TestCase):
    def test_tem_schema_version_e_origem(self):
        resultado = resultado_exemplo()
        self.assertEqual(resultado["schema_version"], "2.0.0")
        self.assertEqual(resultado["achados"][0]["origem"], "nuclei")
        self.assertEqual(resultado["resumo_severidade"]["medium"], 1)
        self.assertEqual(resultado["etapas"][1]["status"], "erro")


class TestRelatoriosTexto(unittest.TestCase):
    def test_markdown_traz_campos_obrigatorios(self):
        texto = gerar_markdown(resultado_exemplo())
        for campo in (
            "medium",
            "https://lab.pedronet.local/",
            "http/missing-header",
            "X-Frame-Options ausente",
            "Corrigir.",
            "2026-12-09",
        ):
            self.assertIn(campo, texto)

    def test_html_traz_campos_obrigatorios(self):
        texto = gerar_html(resultado_exemplo())
        for campo in (
            "medium",
            "https://lab.pedronet.local/",
            "http/missing-header",
            "Corrigir.",
        ):
            self.assertIn(campo, texto)

    def test_salvar_relatorios_cria_tres_arquivos(self):
        with tempfile.TemporaryDirectory() as tmp:
            salvos = salvar_relatorios(resultado_exemplo(), tmp)
            self.assertEqual(set(salvos), {"json", "markdown", "html"})
            dados = json.loads(Path(salvos["json"]).read_text(encoding="utf-8"))
            self.assertEqual(dados["schema_version"], "2.0.0")


class TestConfig(unittest.TestCase):
    def test_carrega_json_e_valida(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as arq:
            json.dump(
                {
                    "threads": 5,
                    "severidade_minima": "high",
                    "etapas": {"katana": False},
                },
                arq,
            )
            caminho = arq.name
        cfg = carregar_config(caminho)
        self.assertEqual(cfg.threads, 5)
        self.assertEqual(cfg.severidade_minima, "high")
        self.assertFalse(cfg.etapa_ativa("katana"))
        self.assertEqual(cfg.validar(), [])

    def test_config_invalida_aponta_erros(self):
        from modules.config import Config

        cfg = Config(threads=0, severidade_minima="grave")
        self.assertTrue(cfg.validar())


if __name__ == "__main__":
    unittest.main()
