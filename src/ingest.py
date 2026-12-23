"""Coleta o catálogo da Fake Store e atualiza os produtos no PostgreSQL."""

import json
import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

if __package__:
    from .config import API_URL, DATA_RAW_PATH
    from .db import cursor
else:
    from config import API_URL, DATA_RAW_PATH
    from db import cursor

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


class CatalogError(ValueError):
    """Resposta inválida da fonte de produtos."""


def fetch_data(url: str) -> list[dict]:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list) or not data:
        raise CatalogError("A fonte de produtos retornou um catálogo vazio ou inválido.")
    return data


def save_raw(data: list[dict], path: str | Path = DATA_RAW_PATH) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_to_db(data: list[dict]) -> None:
    rows = []
    try:
        for item in data:
            rating = item.get("rating") or {}
            rows.append(
                (
                    int(item["id"]),
                    item["title"],
                    item["category"],
                    item.get("description", ""),
                    Decimal(str(item["price"])),
                    item.get("image"),
                    rating.get("rate"),
                    rating.get("count", 0),
                )
            )
    except (AttributeError, InvalidOperation, KeyError, TypeError, ValueError) as exc:
        raise CatalogError("A fonte retornou um produto inválido.") from exc

    # A ordenação mantém a mesma ordem de aquisição de locks em importações simultâneas.
    rows.sort(key=lambda row: row[0])
    with cursor() as db:
        db.executemany(
            """
            INSERT INTO products (id, title, category, description, price, image, rating, rating_count)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title, category = EXCLUDED.category,
                description = EXCLUDED.description, price = EXCLUDED.price,
                image = EXCLUDED.image, rating = EXCLUDED.rating,
                rating_count = EXCLUDED.rating_count
            """,
            rows,
        )


def run() -> int:
    data = fetch_data(API_URL)
    save_raw(data)
    load_to_db(data)
    log.info("%d produtos sincronizados.", len(data))
    return len(data)


if __name__ == "__main__":
    run()
