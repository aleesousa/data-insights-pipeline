"""Gera insights com um modelo local no Ollama."""

import json
import logging
import re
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


MAX_ATTEMPTS = 2
MONEY_PATTERN = re.compile(r"(US\$|R\$)\s*(\d(?:[\d.,]*\d)?)")
FORBIDDEN_PATTERN = re.compile(
    r"\b(vendas?|vendid[oa]s?|receitas?|faturamento|demandas?)\b", re.IGNORECASE
)


class OllamaError(RuntimeError):
    """Falha na comunicação com o Ollama ou na resposta do modelo."""


class ReportValidationError(OllamaError):
    """O relatório gerado contradiz as métricas ou as restrições do prompt."""


def parse_amount(text: str) -> float:
    """Converte valores como 332.50, 332,50, 1.234,56 e 1,234.56 em número."""
    if "," in text and "." in text:
        decimal = "," if text.rfind(",") > text.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        return float(text.replace(thousands, "").replace(decimal, "."))
    if "," in text:
        return float(text.replace(",", "."))
    if "." in text and len(text.rsplit(".", 1)[1]) == 3:
        return float(text.replace(".", ""))
    return float(text)


def known_prices(metrics) -> set[float]:
    """Reúne todos os preços e preços médios presentes nas métricas."""
    prices = set()
    if isinstance(metrics, dict):
        for key, value in metrics.items():
            if key in ("price", "average_price") and isinstance(value, (int, float)):
                prices.add(round(float(value), 2))
            else:
                prices |= known_prices(value)
    elif isinstance(metrics, list):
        for item in metrics:
            prices |= known_prices(item)
    return prices


def validate_report(content: str, metrics: dict) -> list[str]:
    """Lista os problemas do relatório; uma lista vazia indica um relatório válido."""
    problems = []
    prices = known_prices(metrics)
    for currency, amount in MONEY_PATTERN.findall(content):
        if currency == "R$":
            problems.append("valores em reais (R$), mas os preços estão em US$")
        if round(parse_amount(amount), 2) not in prices:
            problems.append(f"valor ausente das métricas ({currency} {amount})")
    terms = sorted({match.lower() for match in FORBIDDEN_PATTERN.findall(content)})
    if terms:
        problems.append("menção a dados fora do catálogo (" + ", ".join(terms) + ")")
    return list(dict.fromkeys(problems))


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


def generate_valid_insights(summary: str) -> str:
    metrics = json.loads(summary)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        insights = generate_insights(summary)
        problems = validate_report(insights, metrics)
        if not problems:
            return insights
        log.warning("Relatório rejeitado (tentativa %d/%d): %s", attempt, MAX_ATTEMPTS, "; ".join(problems))
    raise ReportValidationError(
        f"O relatório gerado foi rejeitado e não foi salvo: {'; '.join(problems)}. "
        "Tente novamente ou use um modelo maior."
    )


def run() -> str:
    insights = generate_valid_insights(transform.run())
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
