"""Testes unitários de validação, normalização e deduplicação."""

import unittest

from modules.validation import (
    deduplicar,
    dominio_no_escopo,
    normalizar_url,
    severidade_atende,
    validar_dominio,
)


class TestValidarDominio(unittest.TestCase):
    def test_dominio_valido(self):
        self.assertTrue(validar_dominio("lab.pedronet.local"))
        self.assertTrue(validar_dominio("app.lab.pedronet.local"))

    def test_dominio_invalido(self):
        self.assertFalse(validar_dominio(""))
        self.assertFalse(validar_dominio("https://lab.pedronet.local"))
        self.assertFalse(validar_dominio("lab.pedronet.local:8080"))
        self.assertFalse(validar_dominio("dominio sem espaco"))
        self.assertFalse(validar_dominio("-invalido.local"))


class TestEscopo(unittest.TestCase):
    def test_dominio_no_escopo(self):
        escopo = ["lab.pedronet.local"]
        self.assertTrue(dominio_no_escopo("lab.pedronet.local", escopo))
        self.assertTrue(dominio_no_escopo("app.lab.pedronet.local", escopo))
        self.assertFalse(dominio_no_escopo("lab.pedronet.local.evil.local", escopo))
        self.assertFalse(dominio_no_escopo("outro.local", escopo))


class TestNormalizarUrl(unittest.TestCase):
    def test_normaliza_host_e_porta(self):
        self.assertEqual(
            normalizar_url("HTTPS://Lab.Pedronet.Local:443/a#b"),
            "https://lab.pedronet.local/a",
        )
        self.assertEqual(
            normalizar_url("lab.pedronet.local"), "https://lab.pedronet.local/"
        )

    def test_preserva_query(self):
        self.assertEqual(
            normalizar_url("https://lab.pedronet.local/busca?q=1"),
            "https://lab.pedronet.local/busca?q=1",
        )


class TestDeduplicar(unittest.TestCase):
    def test_preserva_primeira_origem(self):
        itens = [
            {"url": "https://a.local/", "origem": "httpx"},
            {"url": "https://a.local/", "origem": "katana"},
            {"url": "https://b.local/", "origem": "katana"},
        ]
        resultado = deduplicar(itens, chave="url")
        self.assertEqual(len(resultado), 2)
        self.assertEqual(resultado[0]["origem"], "httpx")


class TestSeveridade(unittest.TestCase):
    def test_severidade_minima(self):
        self.assertTrue(severidade_atende("high", "low"))
        self.assertTrue(severidade_atende("low", "low"))
        self.assertFalse(severidade_atende("info", "low"))
        self.assertFalse(severidade_atende("low", "medium"))


if __name__ == "__main__":
    unittest.main()
