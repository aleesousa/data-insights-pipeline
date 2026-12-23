"""Modelos de resposta da API, usados na validação e na documentação em /docs."""

from datetime import datetime

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str = Field(examples=["ok"])


class ErrorDetail(BaseModel):
    detail: str = Field(examples=["Banco indisponível. Confira a configuração da conexão."])


class Product(BaseModel):
    id: int = Field(description="ID do produto na fonte.")
    title: str
    category: str
    description: str
    price: float = Field(description="Preço em USD.")
    image: str | None = None
    rating: float | None = Field(description="Nota de 0 a 5; nulo quando o produto não tem avaliação.")
    rating_count: int = Field(description="Quantidade de avaliações.")


class ImportResult(BaseModel):
    imported: int = Field(description="Quantidade de produtos recebidos e processados.")


class ReportEntry(BaseModel):
    id: int
    created_at: datetime


class CategoryMetrics(BaseModel):
    category: str
    products: int
    average_price: float
    average_rating: float | None = Field(description="Nulo quando nenhum produto da categoria tem nota.")


class RankedProduct(BaseModel):
    id: int
    title: str
    category: str
    price: float
    rating: float | None


class CategoryPrice(BaseModel):
    category: str
    average_price: float


class CategoryRating(BaseModel):
    category: str
    average_rating: float


class Highlights(BaseModel):
    """Comparações prontas, calculadas no código, que alimentam o relatório."""

    most_expensive_category: CategoryPrice
    cheapest_category: CategoryPrice
    category_price_ratio: float | None = Field(
        description="Preço médio da categoria mais cara dividido pelo da mais barata; nulo se o menor for zero."
    )
    products_above_average_price: int
    categories_above_average_price: list[str]
    best_rated_category: CategoryRating | None
    worst_rated_category: CategoryRating | None
    most_expensive_product: RankedProduct
    cheapest_product: RankedProduct


class Metrics(BaseModel):
    product_count: int
    category_count: int
    average_price: float | None = Field(description="Nulo quando o catálogo está vazio.")
    categories: list[CategoryMetrics]
    top_products: list[RankedProduct] = Field(description="Até cinco produtos com as maiores notas.")
    highlights: Highlights | None = Field(description="Nulo quando o catálogo está vazio.")
