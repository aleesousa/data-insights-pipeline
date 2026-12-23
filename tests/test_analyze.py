"""Testes dos achados, da validação e da montagem do relatório, sem acessar o Ollama nem o banco."""

import json
import unittest
from unittest import mock

from src import analyze
from src.transform import transform


def product(id, category, price, rating, title=None):
    return {"id": id, "title": title or f"Produto {id}", "category": category, "price": price, "rating": rating}


CATALOG = [
    product(1, "electronics", 1200.0, 2.0, title="Monitor 4K 27"),
    product(2, "electronics", 100.0, 4.0),
    product(3, "jewelery", 300.0, 3.5),
    product(4, "women's clothing", 20.0, 4.5),
    product(5, "women's clothing", 40.0, 4.4),
]
METRICS = transform(CATALOG)
FINDINGS = analyze.build_findings(METRICS)
VALID = {
    "resumo": "Eletrônicos concentram os preços mais altos, e Moda feminina tem as melhores notas.",
    "alertas": ["O produto mais caro tem nota baixa.", "Eletrônicos ficam abaixo das demais em nota."],
    "recomendacoes": ["Revisar o Monitor 4K 27.", "Destacar Moda feminina."],
}


class FormatTest(unittest.TestCase):
    def test_moeda_em_dolar_com_formato_brasileiro(self):
        self.assertEqual(analyze.money(1234.5), "US$ 1.234,50")
        self.assertEqual(analyze.money(7.95), "US$ 7,95")

    def test_enumeracao(self):
        self.assertEqual(analyze.enumerate_pt(["A"]), "A")
        self.assertEqual(analyze.enumerate_pt(["A", "B", "C"]), "A, B e C")


class BuildFindingsTest(unittest.TestCase):
    def test_achados_usam_os_valores_das_metricas(self):
        text = "\n".join(FINDINGS)
        self.assertIn("O catálogo tem 5 produtos em 3 categorias, com preço médio geral de US$ 332,00.", text)
        self.assertIn(
            "Eletrônicos é a categoria mais cara, com preço médio de US$ 650,00, "
            "e Moda feminina é a mais barata, com US$ 30,00.",
            text,
        )
        self.assertIn("1 de 5 produtos custam mais que o preço médio geral", text)
        self.assertIn("Moda feminina tem a maior nota média (4,45), e Eletrônicos tem a menor (3,00).", text)
        self.assertIn("O produto mais caro é Monitor 4K 27 (Eletrônicos, US$ 1.200,00, nota 2,00)", text)

    def test_rankings_de_categorias(self):
        self.assertIn(
            "Categorias do maior para o menor preço médio: "
            "Eletrônicos (US$ 650,00), Joias (US$ 300,00), Moda feminina (US$ 30,00).",
            FINDINGS,
        )
        self.assertIn(
            "Categorias da maior para a menor nota média: Moda feminina (4,45), Joias (3,50), Eletrônicos (3,00).",
            FINDINGS,
        )

    def test_categoria_desconhecida_mantem_o_nome_original(self):
        findings = analyze.build_findings(transform([product(1, "toys", 10.0, 4.0), product(2, "books", 5.0, 3.0)]))
        self.assertIn("toys é a categoria mais cara", "\n".join(findings))

    def test_categoria_unica(self):
        findings = analyze.build_findings(transform([product(1, "jewelery", 10.0, None)]))
        self.assertIn("Joias tem preço médio de US$ 10,00.", findings)
        self.assertIn("sem avaliação", "\n".join(findings))


class ValidateInsightsTest(unittest.TestCase):
    def test_texto_valido(self):
        self.assertEqual(analyze.validate_insights(VALID, FINDINGS, METRICS), [])

    def test_numeros_dos_achados_sao_aceitos(self):
        parts = {**VALID, "resumo": "São 5 produtos, com preço médio geral de US$ 332,00."}
        self.assertEqual(analyze.validate_insights(parts, FINDINGS, METRICS), [])

    def test_numero_inventado(self):
        parts = {**VALID, "alertas": ["A nota média deveria chegar a 4,90."]}
        self.assertEqual(analyze.validate_insights(parts, FINDINGS, METRICS), ["números ausentes dos achados (4,90)"])

    def test_algarismos_em_nomes_de_produtos_sao_ignorados(self):
        parts = {**VALID, "recomendacoes": ["Revisar o Monitor 4K 27, o item mais caro."]}
        self.assertEqual(analyze.validate_insights(parts, FINDINGS, METRICS), [])

    def test_termos_fora_do_catalogo(self):
        parts = {**VALID, "alertas": ["Pode haver perda de Vendas e menor demanda."]}
        self.assertEqual(
            analyze.validate_insights(parts, FINDINGS, METRICS),
            ["menção a dados fora do catálogo (demanda, vendas)"],
        )

    def test_palavras_parecidas_nao_contam(self):
        parts = {**VALID, "resumo": "O vendedor revendeu antes do vendaval."}
        self.assertEqual(analyze.validate_insights(parts, FINDINGS, METRICS), [])


class ParseInsightsTest(unittest.TestCase):
    def test_resposta_valida(self):
        self.assertEqual(analyze.parse_insights(json.dumps(VALID)), VALID)

    def test_resposta_fora_do_formato(self):
        for content in ["texto solto", json.dumps({"resumo": "x"}), json.dumps({**VALID, "alertas": "x"})]:
            with self.subTest(content=content), self.assertRaises(analyze.OllamaError):
                analyze.parse_insights(content)

    def test_resposta_incompleta(self):
        with self.assertRaises(analyze.OllamaError):
            analyze.parse_insights(json.dumps({**VALID, "recomendacoes": [" "]}))


class RenderReportTest(unittest.TestCase):
    def test_secoes_em_ordem(self):
        report = analyze.render_report("01/01/2027 10:00", FINDINGS, VALID)
        headings = [line for line in report.splitlines() if line.startswith("#")]
        self.assertEqual(
            headings,
            [
                "# Relatório de 01/01/2027 10:00",
                "## Resumo executivo",
                "## Principais achados",
                "## Alertas e riscos",
                "## Recomendações",
            ],
        )
        self.assertIn("- " + FINDINGS[0], report)
        self.assertIn("2. Destacar Moda feminina.", report)

    def test_sem_emojis(self):
        report = analyze.render_report("01/01/2027 10:00", FINDINGS, VALID)
        self.assertTrue(all(ord(char) < 0x2000 for char in report), report)


INVALID = {**VALID, "resumo": "Vendas em alta."}


class RunTest(unittest.TestCase):
    summary = json.dumps(METRICS)

    def run_with(self, *responses):
        with (
            mock.patch.object(analyze.transform, "run", return_value=self.summary),
            mock.patch.object(analyze, "generate_insights", side_effect=list(responses)) as generate,
            mock.patch.object(analyze, "save_report") as save,
        ):
            try:
                return analyze.run(), generate, save
            except analyze.ReportValidationError as exc:
                return exc, generate, save

    def test_relatorio_valido_e_salvo(self):
        report, _, save = self.run_with(VALID)
        save.assert_called_once_with(report)
        self.assertIn(VALID["resumo"], report)
        self.assertIn(FINDINGS[0], report)

    def test_tenta_novamente_quando_o_primeiro_e_invalido(self):
        report, generate, save = self.run_with(INVALID, VALID)
        self.assertEqual(generate.call_count, 2)
        save.assert_called_once_with(report)

    def test_relatorio_invalido_nao_e_salvo(self):
        error, _, save = self.run_with(INVALID, INVALID)
        self.assertIsInstance(error, analyze.ReportValidationError)
        self.assertIn("não foi salvo", str(error))
        save.assert_not_called()

    def test_erro_de_validacao_e_tratado_como_falha_do_modelo(self):
        # A API converte OllamaError em HTTP 502 com a mensagem em português.
        self.assertTrue(issubclass(analyze.ReportValidationError, analyze.OllamaError))


if __name__ == "__main__":
    unittest.main()
