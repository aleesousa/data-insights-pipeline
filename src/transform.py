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


def order_by_rating(products: list[dict]) -> list[dict]:
    """Ordena por nota decrescente, avaliações decrescentes e ID; produtos sem nota vão para o fim."""

    def key(product: dict) -> tuple:
        rating = product["rating"]
        if rating is None:
            return (1, 0, 0, product["id"])
        return (0, -float(rating), -product["rating_count"], product["id"])

    return sorted(products, key=key)


def transform(products: list[dict]) -> dict:
    frame = pd.DataFrame(products, columns=["id", "title", "category", "price", "rating"])
    frame[["price", "rating"]] = frame[["price", "rating"]].astype(float)
    categories = (
        frame.groupby("category", as_index=False)
        .agg(products=("id", "size"), average_price=("price", "mean"), average_rating=("rating", "mean"))
        .sort_values(["products", "category"], ascending=[False, True])
        .round(2)
    )
    top_products = frame.dropna(subset=["rating"]).sort_values(["rating", "id"], ascending=[False, True]).head(5)
    average_price = None if frame.empty else round(float(frame["price"].mean()), 2)
    return {
        "product_count": len(frame),
        "category_count": len(categories),
        "average_price": average_price,
        "categories": json.loads(categories.to_json(orient="records")),
        "top_products": json.loads(top_products.to_json(orient="records")),
        "highlights": highlights(frame, categories, average_price),
    }


def _first(frame: pd.DataFrame, by: list[str], ascending: list[bool], fields: list[str]) -> dict:
    row = frame.sort_values(by, ascending=ascending).iloc[0]
    return json.loads(row[fields].to_json())


def highlights(frame: pd.DataFrame, categories: pd.DataFrame, average_price: float | None) -> dict | None:
    """Comparações prontas para o LLM não precisar comparar números.

    Usa as médias por categoria já arredondadas, para coincidir com os valores em `categories`.
    Empates são resolvidos pelo nome da categoria ou pelo ID do produto, em ordem crescente.
    """
    if frame.empty:
        return None

    most_expensive = _first(categories, ["average_price", "category"], [False, True], ["category", "average_price"])
    cheapest = _first(categories, ["average_price", "category"], [True, True], ["category", "average_price"])
    rated = categories.dropna(subset=["average_rating"])
    rating_fields = ["category", "average_rating"]
    product_fields = ["id", "title", "category", "price", "rating"]
    best_rated = worst_rated = None
    if not rated.empty:
        best_rated = _first(rated, ["average_rating", "category"], [False, True], rating_fields)
        worst_rated = _first(rated, ["average_rating", "category"], [True, True], rating_fields)
    price_ratio = None
    if cheapest["average_price"] > 0:
        price_ratio = round(most_expensive["average_price"] / cheapest["average_price"], 2)
    return {
        "most_expensive_category": most_expensive,
        "cheapest_category": cheapest,
        "category_price_ratio": price_ratio,
        "products_above_average_price": int((frame["price"] > average_price).sum()),
        "categories_above_average_price": sorted(
            categories.loc[categories["average_price"] > average_price, "category"].tolist()
        ),
        "best_rated_category": best_rated,
        "worst_rated_category": worst_rated,
        "most_expensive_product": _first(frame, ["price", "id"], [False, True], product_fields),
        "cheapest_product": _first(frame, ["price", "id"], [True, True], product_fields),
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
