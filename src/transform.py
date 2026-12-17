"""Calcula métricas do catálogo e prepara o contexto enviado ao Ollama."""

import json

import pandas as pd

if __package__:
    from .config import DATA_SUMMARY_PATH
    from .db import list_products
else:
    from config import DATA_SUMMARY_PATH
    from db import list_products


class EmptyCatalogError(ValueError):
    """O catálogo ainda não contém produtos."""


def transform(products: list[dict]) -> dict:
    frame = pd.DataFrame(products, columns=["id", "title", "category", "price", "rating"])
    frame[["price", "rating"]] = frame[["price", "rating"]].astype(float)
    categories = (
        frame.groupby("category", as_index=False)
        .agg(products=("id", "size"), average_price=("price", "mean"), average_rating=("rating", "mean"))
        .sort_values(["products", "category"], ascending=[False, True])
        .round(2)
    )
    top_products = (
        frame.dropna(subset=["rating"])
        .sort_values(["rating", "id"], ascending=[False, True])
        .head(5)
    )
    average_price = frame["price"].mean()
    return {
        "product_count": len(frame),
        "category_count": len(categories),
        "average_price": None if frame.empty else round(float(average_price), 2),
        "categories": json.loads(categories.to_json(orient="records")),
        "top_products": json.loads(top_products.to_json(orient="records")),
    }


def run() -> str:
    metrics = transform(list_products())
    if not metrics["product_count"]:
        raise EmptyCatalogError("Importe produtos antes de gerar insights.")

    summary = json.dumps(metrics, ensure_ascii=False, indent=2)
    DATA_SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_SUMMARY_PATH.write_text(summary + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(run())
