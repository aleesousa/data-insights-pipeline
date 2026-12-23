"""Testes da leitura do endereço do Ollama a partir do ambiente."""

import importlib
import os
import unittest
from unittest import mock

from src import config


def load_config(**env):
    with mock.patch.dict(os.environ, env), mock.patch("dotenv.load_dotenv"):
        return importlib.reload(config)


class OllamaUrlTest(unittest.TestCase):
    def tearDown(self):
        importlib.reload(config)

    def test_padrao_local(self):
        self.assertEqual(load_config(OLLAMA_URL="").OLLAMA_URL, "http://127.0.0.1:11434")

    def test_endereco_configurado_sem_barra_final(self):
        self.assertEqual(load_config(OLLAMA_URL="http://ollama:11434/").OLLAMA_URL, "http://ollama:11434")


if __name__ == "__main__":
    unittest.main()
