"""Provedores de LLM: o Ollama local ou uma API hospedada compatível com a da OpenAI.

Cada provedor recebe o prompt de sistema, a mensagem do usuário e o esquema JSON esperado,
e devolve o texto da resposta. A interpretação e a validação do texto ficam em analyze.py.
"""

from urllib.parse import urlsplit

import requests

if __package__:
    from . import config
else:
    import config

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}

# Modelos que raciocinam antes de responder gastam esse limite também com o raciocínio;
# com 1000 tokens, o JSON do relatório chegava cortado.
HOSTED_MAX_TOKENS = 4096


class LLMError(RuntimeError):
    """Falha na configuração do provedor, na comunicação com ele ou na resposta do modelo."""


def _content(text: object) -> str:
    if not isinstance(text, str) or not text.strip():
        raise LLMError("O modelo retornou um relatório vazio.")
    return text


class OllamaProvider:
    """Modelo local servido pelo Ollama, pela API nativa /api/chat."""

    def __init__(self, url: str, model: str):
        self.url = url.rstrip("/")
        self.model = model

    @property
    def description(self) -> str:
        return f"Ollama ({self.model})"

    def complete(self, system: str, user: str, schema: dict) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": False,
            "format": schema,
            "options": {"temperature": 0.4, "num_predict": 1000},
        }
        with requests.Session() as session:
            # O Ollama é local: um proxy do ambiente não deve interceptar o pedido.
            session.trust_env = False
            try:
                response = session.post(f"{self.url}/api/chat", json=payload, timeout=(5, 180), allow_redirects=False)
            except requests.Timeout as exc:
                raise LLMError("O Ollama excedeu o tempo limite de resposta.") from exc
            except requests.RequestException as exc:
                raise LLMError(
                    f"Ollama indisponível em {self.url}. Inicie o aplicativo, execute ollama serve "
                    "ou confira OLLAMA_URL."
                ) from exc

        if response.status_code == 404:
            raise LLMError(f"Modelo {self.model} ausente. Execute ollama pull {self.model}.")
        if response.status_code != 200:
            raise LLMError(f"Falha na geração local (HTTP {response.status_code} do Ollama).")
        try:
            text = response.json()["message"]["content"]
        except (ValueError, TypeError, KeyError) as exc:
            raise LLMError("O Ollama retornou uma resposta inválida.") from exc
        return _content(text)


class OpenAICompatibleProvider:
    """API hospedada no formato /chat/completions da OpenAI, como Groq, OpenAI ou OpenRouter."""

    def __init__(self, url: str, api_key: str, model: str):
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.model = model

    @property
    def description(self) -> str:
        return f"{urlsplit(self.url).hostname} ({self.model})"

    def complete(self, system: str, user: str, schema: dict) -> str:
        # Nem todo provedor aceita json_schema; o formato é conferido depois, em analyze.parse_insights.
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.4,
            "max_tokens": HOSTED_MAX_TOKENS,
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        with requests.Session() as session:
            try:
                # Sem redirecionamentos, para que a chave não seja reenviada a outro endereço.
                response = session.post(
                    f"{self.url}/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=(5, 180),
                    allow_redirects=False,
                )
            except requests.Timeout as exc:
                raise LLMError("O provedor de LLM excedeu o tempo limite de resposta.") from exc
            except requests.RequestException as exc:
                raise LLMError("Provedor de LLM indisponível. Confira a conexão e LLM_API_URL.") from exc

        if response.status_code in (401, 403):
            raise LLMError("O provedor de LLM recusou a chave de API. Confira LLM_API_KEY.")
        if response.status_code == 404:
            raise LLMError(f"Modelo {self.model} não encontrado no provedor. Confira LLM_MODEL e LLM_API_URL.")
        if response.status_code == 429:
            raise LLMError("Limite de uso do provedor de LLM atingido. Tente novamente mais tarde.")
        if response.status_code != 200:
            raise LLMError(f"Falha na geração (HTTP {response.status_code} do provedor de LLM).")
        try:
            choice = response.json()["choices"][0]
            text = choice["message"]["content"]
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            raise LLMError("O provedor de LLM retornou uma resposta inválida.") from exc
        if choice.get("finish_reason") == "length":
            raise LLMError(
                "A resposta do modelo foi cortada pelo limite de tokens. Tente novamente ou use outro modelo."
            )
        return _content(text)


Provider = OllamaProvider | OpenAICompatibleProvider


def get_provider() -> Provider:
    """Monta o provedor configurado. Só é chamado ao gerar um relatório, para que o restante
    da aplicação funcione mesmo com o LLM mal configurado."""
    if config.LLM_PROVIDER == "ollama":
        return OllamaProvider(config.OLLAMA_URL, config.OLLAMA_MODEL)
    if config.LLM_PROVIDER == "openai":
        missing = [name for name in ("LLM_API_KEY", "LLM_MODEL") if not getattr(config, name)]
        if missing:
            raise LLMError(f"Configure {' e '.join(missing)} para usar LLM_PROVIDER=openai.")
        parts = urlsplit(config.LLM_API_URL)
        if parts.scheme != "https" and parts.hostname not in LOCAL_HOSTS:
            raise LLMError("LLM_API_URL precisa usar HTTPS para que a chave de API não trafegue sem criptografia.")
        return OpenAICompatibleProvider(config.LLM_API_URL, config.LLM_API_KEY, config.LLM_MODEL)
    raise LLMError(f"LLM_PROVIDER inválido: {config.LLM_PROVIDER}. Use ollama ou openai.")
