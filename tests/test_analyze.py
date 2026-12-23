"""Testes da validação de relatórios, sem acessar o Ollama nem o banco."""

import json
import unittest
from unittest import mock

from src import analyze

METRICS = {
    "average_price": 162.05,
    "categories": [
        {"category": "electronics", "average_price": 332.5},
        {"category": "women's clothing", "average_price": 26.29},
    ],
    "top_products": [{"id": 5, "price": 695.0}],
    "highlights": {"most_expensive_product": {"id": 14, "price": 999.99}},
}
VALID = "Eletrônicos têm preço médio de US$ 332,50, e o produto mais caro custa US$ 999.99."


class ParseAmountTest(unittest.TestCase):
    def test_formatos(self):
        cases = {"332.50": 332.5, "332,50": 332.5, "1.234,56": 1234.56, "1,234.56": 1234.56, "1.000": 1000.0, "695": 695.0}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(analyze.parse_amount(text), expected)


class ValidateReportTest(unittest.TestCase):
    def test_relatorio_valido(self):
        self.assertEqual(analyze.validate_report(VALID, METRICS), [])

    def test_aceita_precos_de_qualquer_nivel_das_metricas(self):
        text = "Média geral US$162,05; destaque US$ 695; roupas US$ 26.29."
        self.assertEqual(analyze.validate_report(text, METRICS), [])

    def test_valor_inventado(self):
        problems = analyze.validate_report("O preço médio é US$ 150,00.", METRICS)
        self.assertEqual(problems, ["valor ausente das métricas (US$ 150,00)"])

    def test_moeda_em_reais(self):
        problems = analyze.validate_report("Custa R$ 332,50 e R$ 26,29.", METRICS)
        self.assertEqual(problems, ["valores em reais (R$), mas os preços estão em US$"])

    def test_termos_fora_do_catalogo(self):
        text = "Pode haver perda de Vendas e menor demanda; itens mais vendidos."
        problems = analyze.validate_report(text, METRICS)
        self.assertEqual(problems, ["menção a dados fora do catálogo (demanda, vendas, vendidos)"])

    def test_palavras_parecidas_nao_contam(self):
        self.assertEqual(analyze.validate_report("O vendedor revendeu; vendaval.", METRICS), [])


class GenerateValidInsightsTest(unittest.TestCase):
    summary = json.dumps(METRICS)

    def test_tenta_novamente_quando_o_primeiro_e_invalido(self):
        with mock.patch.object(analyze, "generate_insights", side_effect=["Custa US$ 1,00.", VALID]) as generate:
            self.assertEqual(analyze.generate_valid_insights(self.summary), VALID)
        self.assertEqual(generate.call_count, 2)

    def test_falha_apos_todas_as_tentativas(self):
        with mock.patch.object(analyze, "generate_insights", return_value="Mais vendidos."):
            with self.assertRaises(analyze.ReportValidationError) as ctx:
                analyze.generate_valid_insights(self.summary)
        self.assertIn("não foi salvo", str(ctx.exception))

    def test_erro_de_validacao_e_tratado_como_falha_do_modelo(self):
        # A API converte OllamaError em HTTP 502 com a mensagem em português.
        self.assertTrue(issubclass(analyze.ReportValidationError, analyze.OllamaError))

    def test_relatorio_invalido_nao_e_salvo(self):
        with mock.patch.object(analyze.transform, "run", return_value=self.summary), \
             mock.patch.object(analyze, "generate_insights", return_value="Mais vendidos."), \
             mock.patch.object(analyze, "save_report") as save:
            with self.assertRaises(analyze.ReportValidationError):
                analyze.run()
        save.assert_not_called()

    def test_relatorio_valido_e_salvo(self):
        with mock.patch.object(analyze.transform, "run", return_value=self.summary), \
             mock.patch.object(analyze, "generate_insights", return_value=VALID), \
             mock.patch.object(analyze, "save_report") as save:
            report = analyze.run()
        save.assert_called_once_with(report)
        self.assertIn(VALID, report)


if __name__ == "__main__":
    unittest.main()
