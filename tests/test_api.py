"""Testes das rotas HTTP com o TestClient, sem acessar o banco, a Fake Store nem o Ollama."""

import logging
import unittest
from datetime import UTC, datetime
from decimal import Decimal
from unittest import mock

import psycopg2
import psycopg2.errors
import requests
from fastapi.testclient import TestClient

from src import analyze, api, ingest, transform


def row(id, category, price, rating, rating_count=0):
    """Produto no formato devolvido pelo banco, com Decimal nos campos numéricos."""
    return {
        "id": id,
        "title": f"Produto {id}",
        "category": category,
        "description": "Descrição",
        "price": Decimal(price),
        "image": f"https://exemplo.com/{id}.jpg",
        "rating": None if rating is None else Decimal(rating),
        "rating_count": rating_count,
    }


CATALOG = [
    row(1, "electronics", "999.99", "3.10", 40),
    row(2, "jewelery", "12.50", None),
    row(3, "electronics", "50.00", "4.80", 120),
    row(4, "women's clothing", "20.00", "4.80", 300),
]
# O TestClient registra cada requisição em INFO; nos testes isso só polui a saída.
logging.getLogger("httpx").setLevel(logging.WARNING)

REPORT = "# Relatório de 01/01/2027 10:00\n\n## Resumo executivo\n\nTexto.\n"


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def patch(self, target, attribute, **kwargs):
        patcher = mock.patch.object(target, attribute, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def assertError(self, response, status, detail):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.headers["content-type"], "application/json")
        self.assertIn(detail, response.json()["detail"])


class SistemaTest(ApiTestCase):
    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_painel(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Data Insights", response.text)

    def test_arquivos_estaticos(self):
        self.assertEqual(self.client.get("/static/dashboard.js").status_code, 200)


class ProdutosTest(ApiTestCase):
    def test_lista_ordenada_por_avaliacao(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        response = self.client.get("/products")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p["id"] for p in response.json()], [4, 3, 1, 2])

    def test_decimais_do_banco_viram_numeros(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        first = self.client.get("/products").json()[0]
        self.assertEqual(
            first,
            {
                "id": 4,
                "title": "Produto 4",
                "category": "women's clothing",
                "description": "Descrição",
                "price": 20.0,
                "image": "https://exemplo.com/4.jpg",
                "rating": 4.8,
                "rating_count": 300,
            },
        )

    def test_produto_sem_nota(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        last = self.client.get("/products").json()[-1]
        self.assertIsNone(last["rating"])

    def test_importacao(self):
        run = self.patch(api.ingest, "run", return_value=20)
        response = self.client.post("/products/import")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"imported": 20})
        run.assert_called_once_with()

    def test_falha_na_fonte(self):
        for error in [requests.ConnectionError("sem rede"), ingest.CatalogError("inválido")]:
            with self.subTest(error=type(error).__name__):
                self.patch(api.ingest, "run", side_effect=error)
                response = self.client.post("/products/import")
                self.assertError(response, 502, "Falha na coleta de produtos")


class BancoIndisponivelTest(ApiTestCase):
    def test_esquema_ausente(self):
        self.patch(api.db, "list_products", side_effect=psycopg2.errors.UndefinedTable("products"))
        self.assertError(self.client.get("/products"), 503, "Aplique sql/schema.sql")

    def test_sem_conexao(self):
        self.patch(api.db, "list_reports", side_effect=psycopg2.OperationalError("recusada"))
        self.assertError(self.client.get("/insights/history"), 503, "Banco indisponível")

    def test_outro_erro_do_banco(self):
        self.patch(api.db, "list_products", side_effect=psycopg2.DataError("valor"))
        self.assertError(self.client.get("/insights/metrics"), 503, "Falha ao acessar os dados")

    def test_detalhes_do_erro_nao_vazam(self):
        self.patch(api.db, "list_products", side_effect=psycopg2.OperationalError("senha=segredo"))
        self.assertNotIn("segredo", self.client.get("/products").text)


class MetricasTest(ApiTestCase):
    def test_metricas_do_catalogo(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        response = self.client.get("/insights/metrics")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["product_count"], 4)
        self.assertEqual(body["category_count"], 3)
        self.assertEqual(body["highlights"]["most_expensive_category"]["category"], "electronics")
        self.assertIsNone(next(c for c in body["categories"] if c["category"] == "jewelery")["average_rating"])

    def test_metricas_iguais_as_do_transform(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        self.assertEqual(self.client.get("/insights/metrics").json(), transform.transform(CATALOG))

    def test_catalogo_vazio(self):
        self.patch(api.db, "list_products", return_value=[])
        body = self.client.get("/insights/metrics").json()
        self.assertEqual(body["product_count"], 0)
        self.assertIsNone(body["average_price"])
        self.assertIsNone(body["highlights"])


class RelatoriosTest(ApiTestCase):
    def assertMarkdown(self, response, text=REPORT):
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.headers["content-type"].startswith("text/markdown"))
        self.assertEqual(response.text, text)

    def test_gera_relatorio(self):
        self.patch(api.analyze, "run", return_value=REPORT)
        self.assertMarkdown(self.client.post("/insights"))

    def test_catalogo_vazio_ao_gerar(self):
        self.patch(api.analyze, "run", side_effect=transform.EmptyCatalogError("Importe produtos antes."))
        self.assertError(self.client.post("/insights"), 409, "Importe produtos antes.")

    def test_falha_do_ollama(self):
        self.patch(api.analyze, "run", side_effect=analyze.OllamaError("Ollama indisponível."))
        self.assertError(self.client.post("/insights"), 502, "Ollama indisponível.")

    def test_relatorio_rejeitado_pela_validacao(self):
        error = analyze.ReportValidationError("O relatório gerado foi rejeitado e não foi salvo.")
        self.patch(api.analyze, "run", side_effect=error)
        self.assertError(self.client.post("/insights"), 502, "não foi salvo")

    def test_ultimo_relatorio(self):
        get_report = self.patch(api.db, "get_report", return_value=REPORT)
        self.assertMarkdown(self.client.get("/insights"))
        get_report.assert_called_once_with(None)

    def test_relatorio_por_id(self):
        get_report = self.patch(api.db, "get_report", return_value=REPORT)
        self.assertMarkdown(self.client.get("/insights/history/7"))
        get_report.assert_called_once_with(7)

    def test_relatorio_inexistente(self):
        self.patch(api.db, "get_report", return_value=None)
        for path in ["/insights", "/insights/history/99"]:
            with self.subTest(path=path):
                self.assertError(self.client.get(path), 404, "Relatório não encontrado.")

    def test_id_invalido(self):
        get_report = self.patch(api.db, "get_report")
        self.assertEqual(self.client.get("/insights/history/abc").status_code, 422)
        get_report.assert_not_called()

    def test_historico(self):
        reports = [
            {"id": 2, "created_at": datetime(2027, 1, 2, 9, 30, tzinfo=UTC)},
            {"id": 1, "created_at": datetime(2027, 1, 1, 9, 30, tzinfo=UTC)},
        ]
        self.patch(api.db, "list_reports", return_value=reports)
        response = self.client.get("/insights/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [{"id": 2, "created_at": "2027-01-02T09:30:00Z"}, {"id": 1, "created_at": "2027-01-01T09:30:00Z"}],
        )


class PipelineTest(ApiTestCase):
    def test_importa_e_gera(self):
        calls = mock.Mock()
        calls.ingest.return_value = 20
        calls.analyze.return_value = REPORT
        self.patch(api.ingest, "run", new=calls.ingest)
        self.patch(api.analyze, "run", new=calls.analyze)
        response = self.client.post("/pipeline/run")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text, REPORT)
        self.assertEqual([name for name, *_ in calls.mock_calls], ["ingest", "analyze"])

    def test_falha_na_importacao_interrompe(self):
        self.patch(api.ingest, "run", side_effect=requests.Timeout())
        generate = self.patch(api.analyze, "run")
        self.assertError(self.client.post("/pipeline/run"), 502, "Falha na coleta")
        generate.assert_not_called()


class ExecucaoExclusivaTest(ApiTestCase):
    def test_bloqueia_execucoes_simultaneas(self):
        run = self.patch(api.ingest, "run", return_value=20)
        generate = self.patch(api.analyze, "run", return_value=REPORT)
        api.pipeline_lock.acquire()
        try:
            for path in ["/products/import", "/insights", "/pipeline/run"]:
                with self.subTest(path=path):
                    self.assertError(self.client.post(path), 409, "execução em andamento")
        finally:
            api.pipeline_lock.release()
        run.assert_not_called()
        generate.assert_not_called()

    def test_libera_o_bloqueio_apos_falha(self):
        self.patch(api.analyze, "run", side_effect=analyze.OllamaError("falhou"))
        self.assertEqual(self.client.post("/insights").status_code, 502)
        self.assertFalse(api.pipeline_lock.locked())

    def test_consultas_nao_sao_bloqueadas(self):
        self.patch(api.db, "list_products", return_value=CATALOG)
        api.pipeline_lock.acquire()
        try:
            self.assertEqual(self.client.get("/products").status_code, 200)
        finally:
            api.pipeline_lock.release()


class DocumentacaoTest(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.spec = self.client.get("/openapi.json").json()

    def test_rotas_json_tem_schema(self):
        schemas = {
            ("/health", "get"): "#/components/schemas/Health",
            ("/products/import", "post"): "#/components/schemas/ImportResult",
            ("/insights/metrics", "get"): "#/components/schemas/Metrics",
        }
        for (path, method), ref in schemas.items():
            with self.subTest(path=path):
                content = self.spec["paths"][path][method]["responses"]["200"]["content"]
                self.assertEqual(content["application/json"]["schema"]["$ref"], ref)

    def test_rotas_de_markdown(self):
        for path, method in [("/insights", "post"), ("/insights", "get"), ("/pipeline/run", "post")]:
            with self.subTest(path=path, method=method):
                responses = self.spec["paths"][path][method]["responses"]
                self.assertIn("text/markdown", responses["200"]["content"])
                self.assertIn("application/json", responses["503"]["content"])

    def test_erros_documentados(self):
        responses = self.spec["paths"]["/insights"]["post"]["responses"]
        self.assertTrue({"409", "502", "503"} <= responses.keys())


if __name__ == "__main__":
    unittest.main()
