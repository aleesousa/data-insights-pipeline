"""Testes dos provedores de LLM, com as requisições HTTP simuladas."""

import json
import unittest
from unittest import mock

import requests

from src import analyze, config, llm

SCHEMA = {"type": "object"}
KEY = "chave-secreta-123"
REPORT = {"resumo": "Resumo.", "alertas": ["Alerta."], "recomendacoes": ["Recomendação."]}


def response(status=200, body=None):
    """Resposta HTTP simulada; body=None faz o .json() falhar como num corpo que não é JSON."""
    result = mock.Mock(status_code=status)
    if body is None:
        result.json.side_effect = ValueError("não é JSON")
    else:
        result.json.return_value = body
    return result


class ProviderTestCase(unittest.TestCase):
    def send(self, provider, result):
        """Chama o provedor com a camada HTTP do requests simulada e devolve (texto ou erro, chamada)."""
        kwargs = {"side_effect": result} if isinstance(result, Exception) else {"return_value": result}
        with mock.patch.object(requests.Session, "request", **kwargs) as request:
            try:
                return provider.complete("sistema", "usuário", SCHEMA), request
            except llm.LLMError as error:
                return error, request

    def assertLLMError(self, outcome, message):
        self.assertIsInstance(outcome, llm.LLMError)
        self.assertIn(message, str(outcome))


class OllamaProviderTest(ProviderTestCase):
    provider = llm.OllamaProvider("http://127.0.0.1:11434/", "qwen3:8b")

    def test_pedido(self):
        text, request = self.send(self.provider, response(body={"message": {"content": '{"resumo": "x"}'}}))
        self.assertEqual(text, '{"resumo": "x"}')
        method, url = request.call_args.args
        payload = request.call_args.kwargs["json"]
        self.assertEqual((method, url), ("POST", "http://127.0.0.1:11434/api/chat"))
        self.assertEqual(payload["model"], "qwen3:8b")
        self.assertEqual(payload["format"], SCHEMA)
        self.assertIs(payload["think"], False)
        self.assertIs(payload["stream"], False)
        self.assertEqual(payload["messages"][0], {"role": "system", "content": "sistema"})

    def test_erros(self):
        cases = [
            (response(404), "ollama pull qwen3:8b"),
            (response(500), "HTTP 500 do Ollama"),
            (requests.Timeout(), "tempo limite"),
            (requests.ConnectionError(), "Ollama indisponível em http://127.0.0.1:11434"),
            (response(200), "resposta inválida"),
            (response(200, {"message": {}}), "resposta inválida"),
            (response(200, {"message": {"content": "  "}}), "relatório vazio"),
        ]
        for result, message in cases:
            with self.subTest(message=message):
                outcome, _ = self.send(self.provider, result)
                self.assertLLMError(outcome, message)


class OpenAICompatibleProviderTest(ProviderTestCase):
    provider = llm.OpenAICompatibleProvider("https://api.groq.com/openai/v1/", KEY, "modelo-x")

    def test_pedido(self):
        body = {"choices": [{"message": {"content": '{"resumo": "x"}'}}]}
        text, request = self.send(self.provider, response(body=body))
        self.assertEqual(text, '{"resumo": "x"}')
        method, url = request.call_args.args
        kwargs = request.call_args.kwargs
        self.assertEqual((method, url), ("POST", "https://api.groq.com/openai/v1/chat/completions"))
        self.assertEqual(kwargs["headers"]["Authorization"], f"Bearer {KEY}")
        self.assertIs(kwargs["allow_redirects"], False)
        self.assertEqual(kwargs["json"]["model"], "modelo-x")
        self.assertEqual(kwargs["json"]["response_format"], {"type": "json_object"})
        self.assertEqual(kwargs["json"]["max_tokens"], llm.HOSTED_MAX_TOKENS)
        self.assertEqual([m["role"] for m in kwargs["json"]["messages"]], ["system", "user"])

    def test_descricao(self):
        self.assertEqual(self.provider.description, "api.groq.com (modelo-x)")

    def test_erros_sem_vazar_a_chave(self):
        cases = [
            (response(401), "recusou a chave de API"),
            (response(403), "recusou a chave de API"),
            (response(404), "Modelo modelo-x não encontrado"),
            (response(429), "Limite de uso"),
            (response(503), "HTTP 503 do provedor"),
            (requests.Timeout(), "tempo limite"),
            (requests.ConnectionError(KEY), "Provedor de LLM indisponível"),
            (response(200), "resposta inválida"),
            (response(200, {"choices": []}), "resposta inválida"),
            (response(200, {"choices": [{"message": {"content": None}}]}), "relatório vazio"),
            (
                response(200, {"choices": [{"message": {"content": '{"resumo": "x'}, "finish_reason": "length"}]}),
                "cortada pelo limite de tokens",
            ),
        ]
        for result, message in cases:
            with self.subTest(message=message):
                outcome, _ = self.send(self.provider, result)
                self.assertLLMError(outcome, message)
                self.assertNotIn(KEY, str(outcome))


class GetProviderTest(unittest.TestCase):
    def configure(self, **values):
        defaults = {
            "LLM_PROVIDER": "openai",
            "LLM_API_URL": "https://api.groq.com/openai/v1",
            "LLM_API_KEY": KEY,
            "LLM_MODEL": "modelo-x",
        }
        patcher = mock.patch.multiple(config, **{**defaults, **values})
        patcher.start()
        self.addCleanup(patcher.stop)

    def assertConfigError(self, message):
        with self.assertRaises(llm.LLMError) as context:
            llm.get_provider()
        self.assertIn(message, str(context.exception))
        self.assertNotIn(KEY, str(context.exception))

    def test_ollama(self):
        self.configure(LLM_PROVIDER="ollama", OLLAMA_URL="http://ollama:11434", OLLAMA_MODEL="qwen3:8b")
        provider = llm.get_provider()
        self.assertIsInstance(provider, llm.OllamaProvider)
        self.assertEqual((provider.url, provider.model), ("http://ollama:11434", "qwen3:8b"))

    def test_api_compativel(self):
        self.configure()
        provider = llm.get_provider()
        self.assertIsInstance(provider, llm.OpenAICompatibleProvider)
        self.assertEqual((provider.url, provider.api_key, provider.model), (config.LLM_API_URL, KEY, "modelo-x"))

    def test_chave_ou_modelo_ausentes(self):
        cases = [
            ({"LLM_API_KEY": ""}, "Configure LLM_API_KEY para"),
            ({"LLM_MODEL": ""}, "Configure LLM_MODEL para"),
            ({"LLM_API_KEY": "", "LLM_MODEL": ""}, "Configure LLM_API_KEY e LLM_MODEL"),
        ]
        for values, message in cases:
            with self.subTest(values=values):
                self.configure(**values)
                self.assertConfigError(message)

    def test_exige_https_fora_da_maquina(self):
        self.configure(LLM_API_URL="http://api.exemplo.com/v1")
        self.assertConfigError("precisa usar HTTPS")

    def test_http_local_permitido(self):
        for url in ["http://localhost:1234/v1", "http://127.0.0.1:1234/v1", "http://host.docker.internal:1234/v1"]:
            with self.subTest(url=url):
                self.configure(LLM_API_URL=url)
                self.assertIsInstance(llm.get_provider(), llm.OpenAICompatibleProvider)

    def test_provedor_desconhecido(self):
        self.configure(LLM_PROVIDER="gemini")
        self.assertConfigError("LLM_PROVIDER inválido: gemini")


class GenerateInsightsTest(unittest.TestCase):
    def test_usa_o_provedor_configurado(self):
        provider = mock.Mock(description="teste")
        provider.complete.return_value = json.dumps(REPORT)
        with mock.patch.object(llm, "get_provider", return_value=provider):
            self.assertEqual(analyze.generate_insights(["Achado um.", "Achado dois."]), REPORT)
        system, user, schema = provider.complete.call_args.args
        self.assertEqual((system, schema), (analyze.SYSTEM_PROMPT, analyze.RESPONSE_SCHEMA))
        self.assertEqual(user, "Achados:\n- Achado um.\n- Achado dois.")

    def test_erro_de_configuracao_vira_falha_do_modelo(self):
        with (
            mock.patch.object(config, "LLM_PROVIDER", "desconhecido"),
            self.assertRaises(analyze.LLMError),
        ):
            analyze.generate_insights(["Achado."])


if __name__ == "__main__":
    unittest.main()
