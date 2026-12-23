"""Testes da ordenação dos produtos por avaliação."""

import random
import unittest
from decimal import Decimal
from unittest.mock import patch

from src import api
from src.transform import order_by_rating


def product(id, rating, rating_count=0):
    return {
        "id": id,
        "title": f"Produto {id}",
        "category": "electronics",
        "rating": rating,
        "rating_count": rating_count,
    }


def ids(products):
    return [item["id"] for item in products]


class OrderByRatingTest(unittest.TestCase):
    def test_nota_decrescente(self):
        catalog = [product(1, 3.9), product(2, 4.7), product(3, 4.1)]
        self.assertEqual(ids(order_by_rating(catalog)), [2, 3, 1])

    def test_desempate_por_quantidade_de_avaliacoes(self):
        catalog = [product(1, 4.5, 10), product(2, 4.5, 300), product(3, 4.5, 50)]
        self.assertEqual(ids(order_by_rating(catalog)), [2, 3, 1])

    def test_desempate_final_por_id(self):
        catalog = [product(7, 4.0, 20), product(3, 4.0, 20), product(5, 4.0, 20)]
        self.assertEqual(ids(order_by_rating(catalog)), [3, 5, 7])

    def test_sem_nota_por_ultimo_ordenados_por_id(self):
        catalog = [product(4, None), product(1, 2.0), product(2, None), product(3, 4.8)]
        self.assertEqual(ids(order_by_rating(catalog)), [3, 1, 2, 4])

    def test_todos_sem_nota_seguem_o_id(self):
        catalog = [product(3, None), product(1, None), product(2, None)]
        self.assertEqual(ids(order_by_rating(catalog)), [1, 2, 3])

    def test_lista_vazia(self):
        self.assertEqual(order_by_rating([]), [])

    def test_valores_decimal_do_banco(self):
        catalog = [product(1, Decimal("3.90")), product(2, Decimal("4.70")), product(3, None)]
        self.assertEqual(ids(order_by_rating(catalog)), [2, 1, 3])

    def test_ordem_deterministica_independente_da_entrada(self):
        catalog = [product(i, [4.5, 3.0, None, 4.5][i % 4], i % 3) for i in range(1, 21)]
        expected = ids(order_by_rating(catalog))
        for seed in range(5):
            shuffled = catalog[:]
            random.Random(seed).shuffle(shuffled)
            self.assertEqual(ids(order_by_rating(shuffled)), expected)

    def test_nao_altera_a_lista_recebida(self):
        catalog = [product(1, 2.0), product(2, 5.0)]
        order_by_rating(catalog)
        self.assertEqual(ids(catalog), [1, 2])


class ProductsEndpointTest(unittest.TestCase):
    def test_get_products_retorna_ordem_por_avaliacao(self):
        catalog = [product(1, None), product(2, 3.5, 10), product(3, 4.9, 5)]
        with patch.object(api.db, "list_products", return_value=catalog):
            self.assertEqual(ids(api.products()), [3, 2, 1])


if __name__ == "__main__":
    unittest.main()
