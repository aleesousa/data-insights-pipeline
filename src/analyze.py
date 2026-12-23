"""Monta relatórios com fatos calculados no código e interpretação de um modelo local no Ollama."""

import json
import logging
import re
from datetime import datetime

import requests

if __package__:
    from . import transform
    from .config import OLLAMA_MODEL, OLLAMA_URL
    from .db import save_report
else:
    import transform
    from config import OLLAMA_MODEL, OLLAMA_URL
    from db import save_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

OLLAMA_CHAT_URL = f"{OLLAMA_URL}/api/chat"
MAX_ATTEMPTS = 2

# Os mesmos nomes exibidos no painel (src/static/dashboard.js).
CATEGORY_LABELS = {
    "electronics": "Eletrônicos",
    "jewelery": "Joias",
    "men's clothing": "Moda masculina",
    "women's clothing": "Moda feminina",
}

SYSTEM_PROMPT = """
Você é um analista de dados sênior especializado em e-commerce.
Você recebe os principais achados de um catálogo de produtos, já calculados e conferidos.
Interprete esses achados para uma equipe não técnica, em português do Brasil.

Regras:
- Use apenas os achados fornecidos. Não invente fatos nem faça comparações que eles não fazem.
- Evite números: eles já aparecem no relatório, ao lado do seu texto. Se precisar de um,
  copie-o exatamente como está nos achados. Nunca calcule nem estime valores.
- Chame as categorias pelos nomes usados nos achados.
- Os dados tratam apenas de preços e avaliações. Não fale de vendas, receita, faturamento
  ou demanda.

Responda em JSON com:
- "resumo": resumo executivo em duas ou três frases;
- "alertas": de dois a quatro alertas ou riscos;
- "recomendacoes": de três a quatro recomendações, da mais para a menos importante.
""".strip()

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "resumo": {"type": "string"},
        "alertas": {"type": "array", "items": {"type": "string"}},
        "recomendacoes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["resumo", "alertas", "recomendacoes"],
}

NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")
FORBIDDEN_PATTERN = re.compile(r"\b(vendas?|vendid[oa]s?|receitas?|faturamento|demandas?)\b", re.IGNORECASE)


class OllamaError(RuntimeError):
    """Falha na comunicação com o Ollama ou na resposta do modelo."""


class ReportValidationError(OllamaError):
    """O texto do modelo desrespeita as restrições do prompt."""


# ── Fatos calculados ───────────────────────────────────────────


def money(value: float) -> str:
    text = f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"US$ {text}"


def decimal(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category)


def enumerate_pt(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " e " + items[-1]


def product_name(product: dict) -> str:
    return product["title"].strip()


def rating_text(rating: float | None) -> str:
    return "sem avaliação" if rating is None else f"nota {decimal(rating)}"


def build_findings(metrics: dict) -> list[str]:
    """Descreve as métricas em frases prontas, sem passar pelo modelo."""
    h = metrics["highlights"]
    expensive, cheap = h["most_expensive_category"], h["cheapest_category"]
    findings = [
        f"O catálogo tem {metrics['product_count']} produtos em {metrics['category_count']} categorias, "
        f"com preço médio geral de {money(metrics['average_price'])}."
    ]

    if expensive["category"] == cheap["category"]:
        findings.append(f"{label(expensive['category'])} tem preço médio de {money(expensive['average_price'])}.")
    else:
        sentence = (
            f"{label(expensive['category'])} é a categoria mais cara, com preço médio de "
            f"{money(expensive['average_price'])}, e {label(cheap['category'])} é a mais barata, "
            f"com {money(cheap['average_price'])}."
        )
        if h["category_price_ratio"]:
            sentence += f" O preço médio da mais cara é {decimal(h['category_price_ratio'])} vezes o da mais barata."
        findings.append(sentence)

    above_products = h["products_above_average_price"]
    findings.append(
        f"{above_products} de {metrics['product_count']} produtos custam mais que o preço médio geral; "
        f"os demais custam o mesmo ou menos."
    )
    above = [label(c) for c in h["categories_above_average_price"]]
    below = [label(c["category"]) for c in metrics["categories"] if label(c["category"]) not in above]
    if above:
        verb = "fica" if len(above) == 1 else "ficam"
        sentence = f"{enumerate_pt(above)} {verb} acima do preço médio geral"
        if below:
            verb_below = "fica" if len(below) == 1 else "ficam"
            sentence += f", e {enumerate_pt(sorted(below))} {verb_below} no mesmo nível ou abaixo"
        findings.append(sentence + ".")

    best, worst = h["best_rated_category"], h["worst_rated_category"]
    if best and best["category"] != worst["category"]:
        findings.append(
            f"{label(best['category'])} tem a maior nota média ({decimal(best['average_rating'])}), "
            f"e {label(worst['category'])} tem a menor ({decimal(worst['average_rating'])})."
        )
    elif best:
        findings.append(f"{label(best['category'])} tem nota média de {decimal(best['average_rating'])}.")

    by_price = sorted(metrics["categories"], key=lambda c: (-c["average_price"], c["category"]))
    findings.append(
        "Categorias do maior para o menor preço médio: "
        + ", ".join(f"{label(c['category'])} ({money(c['average_price'])})" for c in by_price)
        + "."
    )
    rated_categories = [c for c in metrics["categories"] if c["average_rating"] is not None]
    if len(rated_categories) > 1:
        by_rating = sorted(rated_categories, key=lambda c: (-c["average_rating"], c["category"]))
        findings.append(
            "Categorias da maior para a menor nota média: "
            + ", ".join(f"{label(c['category'])} ({decimal(c['average_rating'])})" for c in by_rating)
            + "."
        )

    top, bottom = h["most_expensive_product"], h["cheapest_product"]
    findings.append(
        f"O produto mais caro é {product_name(top)} ({label(top['category'])}, {money(top['price'])}, "
        f"{rating_text(top['rating'])}), e o mais barato é {product_name(bottom)} "
        f"({label(bottom['category'])}, {money(bottom['price'])}, {rating_text(bottom['rating'])})."
    )

    for category in metrics["categories"]:
        rating = category["average_rating"]
        average = "sem avaliações" if rating is None else f"nota média de {decimal(rating)}"
        plural = "produto" if category["products"] == 1 else "produtos"
        findings.append(
            f"{label(category['category'])}: {category['products']} {plural}, "
            f"preço médio de {money(category['average_price'])} e {average}."
        )

    if metrics["top_products"]:
        ranking = "; ".join(
            f"{product_name(p)} ({label(p['category'])}, nota {decimal(p['rating'])})" for p in metrics["top_products"]
        )
        findings.append(f"Produtos com as maiores notas: {ranking}.")
    return findings


def product_titles(metrics: dict) -> list[str]:
    h = metrics["highlights"]
    products = [*metrics["top_products"], h["most_expensive_product"], h["cheapest_product"]]
    return sorted({product_name(p) for p in products}, key=len, reverse=True)


# ── Interpretação pelo modelo ──────────────────────────────────


def generate_insights(findings: list[str]) -> dict:
    log.info("Gerando insights com Ollama (%s) …", OLLAMA_MODEL)
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Achados:\n" + "\n".join(f"- {f}" for f in findings)},
        ],
        "stream": False,
        "think": False,
        "format": RESPONSE_SCHEMA,
        "options": {"temperature": 0.4, "num_predict": 1000},
    }
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(OLLAMA_CHAT_URL, json=payload, timeout=(5, 180), allow_redirects=False)
    except requests.Timeout as exc:
        raise OllamaError("O Ollama excedeu o tempo limite de resposta.") from exc
    except requests.RequestException as exc:
        raise OllamaError(
            f"Ollama indisponível em {OLLAMA_URL}. Inicie o aplicativo, execute ollama serve ou confira OLLAMA_URL."
        ) from exc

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
    return parse_insights(content)


def parse_insights(content: str) -> dict:
    try:
        data = json.loads(content)
        if not all(isinstance(data[key], list) for key in ("alertas", "recomendacoes")):
            raise TypeError("alertas e recomendações devem ser listas")
        parts = {
            "resumo": data["resumo"].strip(),
            "alertas": [item.strip() for item in data["alertas"] if item.strip()],
            "recomendacoes": [item.strip() for item in data["recomendacoes"] if item.strip()],
        }
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise OllamaError("O modelo local retornou um relatório fora do formato esperado.") from exc
    if not all(parts.values()):
        raise OllamaError("O modelo local retornou um relatório incompleto.")
    return parts


def validate_insights(parts: dict, findings: list[str], metrics: dict) -> list[str]:
    """Lista os problemas do texto do modelo; uma lista vazia indica um texto válido."""
    text = "\n".join([parts["resumo"], *parts["alertas"], *parts["recomendacoes"]])
    problems = []
    without_titles = text
    for title in product_titles(metrics):
        without_titles = without_titles.replace(title, "")
    allowed = set(NUMBER_PATTERN.findall("\n".join(findings)))
    unknown = [n for n in dict.fromkeys(NUMBER_PATTERN.findall(without_titles)) if n not in allowed]
    if unknown:
        problems.append("números ausentes dos achados (" + ", ".join(unknown) + ")")
    terms = sorted({match.lower() for match in FORBIDDEN_PATTERN.findall(text)})
    if terms:
        problems.append("menção a dados fora do catálogo (" + ", ".join(terms) + ")")
    return problems


def generate_valid_insights(findings: list[str], metrics: dict) -> dict:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        parts = generate_insights(findings)
        problems = validate_insights(parts, findings, metrics)
        if not problems:
            return parts
        log.warning("Relatório rejeitado (tentativa %d/%d): %s", attempt, MAX_ATTEMPTS, "; ".join(problems))
    raise ReportValidationError(
        f"O relatório gerado foi rejeitado e não foi salvo: {'; '.join(problems)}. "
        "Tente novamente ou use um modelo maior."
    )


# ── Relatório ──────────────────────────────────────────────────


def render_report(timestamp: str, findings: list[str], parts: dict) -> str:
    lines = [
        f"# Relatório de {timestamp}",
        "",
        "## Resumo executivo",
        "",
        parts["resumo"],
        "",
        "## Principais achados",
        "",
    ]
    lines += [f"- {finding}" for finding in findings]
    lines += ["", "## Alertas e riscos", ""]
    lines += [f"- {alert}" for alert in parts["alertas"]]
    lines += ["", "## Recomendações", ""]
    lines += [f"{i}. {item}" for i, item in enumerate(parts["recomendacoes"], 1)]
    return "\n".join(lines) + "\n"


def run() -> str:
    metrics = json.loads(transform.run())
    findings = build_findings(metrics)
    parts = generate_valid_insights(findings, metrics)
    report = render_report(datetime.now().strftime("%d/%m/%Y %H:%M"), findings, parts)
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
