"""Testes das métricas e dos destaques calculados pelo transform."""

import unittest

from src.transform import transform


def product(id, category, price, rating, title=None):
    return {"id": id, "title": title or f"Produto {id}", "category": category, "price": price, "rating": rating}


CATALOG = [
    product(1, "electronics", 900.0, 3.0),
    product(2, "electronics", 100.0, 4.0),
    product(3, "jewelery", 300.0, 2.5),
    product(4, "clothing", 20.0, 4.5),
    product(5, "clothing", 40.0, 4.5),
]


class HighlightsTest(unittest.TestCase):
    def setUp(self):
        self.highlights = transform(CATALOG)["highlights"]

    def test_categorias_extremas_de_preco(self):
        self.assertEqual(
            self.highlights["most_expensive_category"], {"category": "electronics", "average_price": 500.0}
        )
        self.assertEqual(self.highlights["cheapest_category"], {"category": "clothing", "average_price": 30.0})
        self.assertEqual(self.highlights["category_price_ratio"], 16.67)

    def test_categorias_acima_do_preco_medio(self):
        # Preço médio geral: 272,00.
        self.assertEqual(self.highlights["categories_above_average_price"], ["electronics", "jewelery"])

    def test_categorias_extremas_de_avaliacao(self):
        self.assertEqual(self.highlights["best_rated_category"], {"category": "clothing", "average_rating": 4.5})
        self.assertEqual(self.highlights["worst_rated_category"], {"category": "jewelery", "average_rating": 2.5})

    def test_produtos_extremos(self):
        self.assertEqual(self.highlights["most_expensive_product"]["id"], 1)
        self.assertEqual(
            self.highlights["cheapest_product"],
            {"id": 4, "title": "Produto 4", "category": "clothing", "price": 20.0, "rating": 4.5},
        )

    def test_produtos_acima_do_preco_medio(self):
        # Preço médio geral: 272,00; apenas 900 e 300 ficam acima.
        self.assertEqual(self.highlights["products_above_average_price"], 2)

    def test_valores_coincidem_com_metricas_por_categoria(self):
        metrics = transform(CATALOG)
        prices = {c["category"]: c["average_price"] for c in metrics["categories"]}
        expensive = metrics["highlights"]["most_expensive_category"]
        self.assertEqual(prices[expensive["category"]], expensive["average_price"])


class DesempateTest(unittest.TestCase):
    def test_empate_de_preco_usa_nome_da_categoria(self):
        highlights = transform([product(1, "b", 10.0, 4.0), product(2, "a", 10.0, 4.0)])["highlights"]
        self.assertEqual(highlights["most_expensive_category"]["category"], "a")
        self.assertEqual(highlights["cheapest_category"]["category"], "a")
        self.assertEqual(highlights["best_rated_category"]["category"], "a")
        self.assertEqual(highlights["worst_rated_category"]["category"], "a")

    def test_empate_de_produto_usa_menor_id(self):
        highlights = transform([product(7, "a", 50.0, 4.0), product(3, "a", 50.0, 4.0)])["highlights"]
        self.assertEqual(highlights["most_expensive_product"]["id"], 3)
        self.assertEqual(highlights["cheapest_product"]["id"], 3)

    def test_resultado_deterministico(self):
        self.assertEqual(transform(CATALOG), transform(list(reversed(CATALOG))))


class CasosLimiteTest(unittest.TestCase):
    def test_catalogo_vazio(self):
        self.assertIsNone(transform([])["highlights"])

    def test_categoria_sem_avaliacao_fica_fora_dos_extremos_de_nota(self):
        highlights = transform([product(1, "a", 10.0, None), product(2, "b", 20.0, 3.0)])["highlights"]
        self.assertEqual(highlights["best_rated_category"]["category"], "b")
        self.assertEqual(highlights["worst_rated_category"]["category"], "b")

    def test_sem_nenhuma_avaliacao(self):
        highlights = transform([product(1, "a", 10.0, None)])["highlights"]
        self.assertIsNone(highlights["best_rated_category"])
        self.assertIsNone(highlights["worst_rated_category"])

    def test_preco_zero_nao_gera_razao(self):
        highlights = transform([product(1, "a", 0.0, 4.0), product(2, "b", 10.0, 4.0)])["highlights"]
        self.assertIsNone(highlights["category_price_ratio"])


if __name__ == "__main__":
    unittest.main()
