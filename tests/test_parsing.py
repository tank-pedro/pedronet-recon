"""Testes unitários de parsing das saídas de subfinder, httpx, katana e nuclei."""

import json
import unittest

from modules.analysis import parse_nuclei
from modules.crawling import parse_katana
from modules.discovery import parse_httpx, parse_subfinder
from modules.runner import executar_ferramenta


class TestParseSubfinder(unittest.TestCase):
    def test_extrai_e_deduplica(self):
        saida = "app.lab.pedronet.local\nAPP.lab.pedronet.local\napp.lab.pedronet.local\nnao e dominio\n"
        resultado = parse_subfinder(saida)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["dominio"], "app.lab.pedronet.local")
        self.assertEqual(resultado[0]["origem"], "subfinder")

    def test_saida_vazia(self):
        self.assertEqual(parse_subfinder(""), [])


class TestParseHttpx(unittest.TestCase):
    def test_extrai_hosts_ativos(self):
        linha = json.dumps(
            {
                "url": "https://APP.lab.pedronet.local:443/",
                "status-code": 200,
                "title": "Lab",
            }
        )
        resultado = parse_httpx(linha + "\nlinha invalida\n")
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["url"], "https://app.lab.pedronet.local/")
        self.assertEqual(resultado[0]["status_http"], 200)
        self.assertEqual(resultado[0]["origem"], "httpx")


class TestParseKatana(unittest.TestCase):
    def test_extrai_urls(self):
        saida = "https://lab.pedronet.local/\nhttps://lab.pedronet.local/login\nnota sem url\n"
        resultado = parse_katana(saida)
        self.assertEqual(len(resultado), 2)
        self.assertEqual(resultado[0]["origem"], "katana")


class TestParseNuclei(unittest.TestCase):
    def test_filtra_por_severidade_minima(self):
        def linha(sev):
            return json.dumps(
                {
                    "template-id": "http/missing-header",
                    "matched-at": "https://lab.pedronet.local/",
                    "info": {
                        "name": "Cabeçalho ausente",
                        "severity": sev,
                        "description": "d",
                    },
                }
            )

        resultado = parse_nuclei(linha("info") + "\n" + linha("high") + "\n", "low")
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["severidade"], "high")
        self.assertEqual(resultado[0]["origem"], "nuclei")
        self.assertTrue(resultado[0]["recomendacao"])


class TestRunnerOffline(unittest.TestCase):
    def test_modo_offline_nao_executa(self):
        etapa, saida = executar_ferramenta(
            "subfinder", ["subfinder", "-d", "x"], 10, offline=True
        )
        self.assertEqual(etapa.status, "pulado_offline")
        self.assertEqual(saida, "")

    def test_ferramenta_ausente(self):
        etapa, _ = executar_ferramenta(
            "inexistente", ["ferramenta-que-nao-existe-xyz"], 10
        )
        self.assertEqual(etapa.status, "nao_encontrado")
        self.assertTrue(etapa.motivo)


if __name__ == "__main__":
    unittest.main()
