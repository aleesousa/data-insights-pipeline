"""Gera insights com um modelo local no Ollama."""

import logging
from datetime import datetime
import requests

if __package__:
    from . import transform
    from .config import OLLAMA_MODEL
    from .db import save_report
else:
    import transform
    from config import OLLAMA_MODEL
    from db import save_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"

SYSTEM_PROMPT = """
Você é um analista de dados sênior especializado em e-commerce.
Analise as métricas do catálogo e gere insights acionáveis para uma equipe não técnica.
Escreva em português do Brasil e baseie seus achados apenas nos dados fornecidos.
Os dados descrevem produtos, preços e avaliações. Não infira vendas, receita ou demanda
e não crie seções sobre produtos mais vendidos.
Os preços estão em dólares americanos: escreva os valores como US$ (por exemplo, US$ 26,29).
Para comparações entre categorias e produtos, use o campo "highlights", que já traz a
categoria mais cara, a mais barata, a mais bem avaliada, a pior avaliada e os produtos
extremos. Não calcule médias, diferenças ou rankings por conta própria: cite os números
exatamente como aparecem nos dados, sempre com a categoria a que pertencem.

Estruture sua resposta em:
1. 📌 Resumo Executivo (2–3 frases)
2. 🔍 Principais Achados (bullet points com números)
3. ⚠️ Alertas ou Riscos
4. 🚀 Recomendações (priorizadas por impacto)
""".strip()


class OllamaError(RuntimeError):
    """Falha na comunicação com o Ollama ou na resposta do modelo."""


def generate_insights(summary: str) -> str:
    log.info("Gerando insights com Ollama (%s) …", OLLAMA_MODEL)
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M")
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Dados:\n{summary}\n\nData: {timestamp}"},
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.4, "num_predict": 1000},
    }
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(
                OLLAMA_CHAT_URL, json=payload, timeout=(5, 180), allow_redirects=False
            )
    except requests.Timeout as exc:
        raise OllamaError("O Ollama excedeu o tempo limite de resposta.") from exc
    except requests.RequestException as exc:
        raise OllamaError("Ollama indisponível. Inicie o aplicativo ou execute ollama serve.") from exc

    if response.status_code == 404:
        raise OllamaError(f"Modelo {OLLAMA_MODEL} ausente. Execute ollama pull {OLLAMA_MODEL}.")
    if response.status_code != 200:
        raise OllamaError(f"Falha na geração local (HTTP {response.status_code} do Ollama).")

    try:
        content = response.json()["message"]["content"]
    except (ValueError, TypeError, KeyError) as exc:
        raise OllamaError("O Ollama retornou uma resposta inválida.") from exc
    if not isinstance(content, str) or not content.strip():
        raise OllamaError("O modelo local retornou um relatório vazio.")
    return content.strip()


def run() -> str:
    insights = generate_insights(transform.run())
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M")
    report = f"# Insights — {timestamp}\n\n{insights}\n"
    save_report(report)
    log.info("Análise concluída.")
    return report


if __name__ == "__main__":
    report = run()
    print("\n" + "=" * 60)
    print(f"INSIGHTS GERADOS COM OLLAMA ({OLLAMA_MODEL})")
    print("=" * 60)
    print(report, end="")
    print("=" * 60 + "\n")
