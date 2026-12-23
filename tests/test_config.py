"""Testes da leitura das variáveis de ambiente do LLM."""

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


class LLMProviderTest(unittest.TestCase):
    def tearDown(self):
        importlib.reload(config)

    def test_ollama_por_padrao(self):
        self.assertEqual(load_config(LLM_PROVIDER="").LLM_PROVIDER, "ollama")

    def test_nome_normalizado(self):
        self.assertEqual(load_config(LLM_PROVIDER=" OpenAI ").LLM_PROVIDER, "openai")

    def test_api_compativel_aponta_para_o_groq_por_padrao(self):
        self.assertEqual(load_config(LLM_API_URL="").LLM_API_URL, "https://api.groq.com/openai/v1")

    def test_chave_sem_espacos(self):
        self.assertEqual(load_config(LLM_API_KEY="  abc \n").LLM_API_KEY, "abc")


if __name__ == "__main__":
    unittest.main()
