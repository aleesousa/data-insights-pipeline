"""API e interface do catálogo e dos relatórios."""

import logging
from contextlib import contextmanager
from threading import Lock

import psycopg2
import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import analyze, db, ingest, transform
from .config import PROJECT_DIR
from .schemas import ErrorDetail, Health, ImportResult, Metrics, Product, ReportEntry


class MarkdownResponse(Response):
    media_type = "text/markdown"


app = FastAPI(
    title="Data Insights Pipeline",
    description=(
        "Importa o catálogo da Fake Store para o PostgreSQL, calcula métricas com Pandas "
        "e gera relatórios em português com um LLM: o Ollama local ou uma API compatível com a da OpenAI."
    ),
    version="0.1.0",
)
static_dir = PROJECT_DIR / "src" / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")
pipeline_lock = Lock()
log = logging.getLogger(__name__)


ERROR_DESCRIPTIONS = {
    404: "Relatório não encontrado.",
    409: "Outra execução em andamento ou catálogo vazio.",
    502: "Falha na fonte de produtos ou no provedor de LLM.",
    503: "Banco indisponível ou esquema ausente.",
}


def errors(*codes: int, markdown: bool = False) -> dict:
    """Documenta em /docs as respostas de erro de uma rota; os erros são sempre JSON.

    Em rotas de Markdown, `model` faria o FastAPI documentar o erro como text/markdown,
    então o schema é referenciado diretamente.
    """
    if markdown:
        error = {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorDetail"}}}}
    else:
        error = {"model": ErrorDetail}
    responses = {code: {**error, "description": ERROR_DESCRIPTIONS[code]} for code in (*codes, 503)}
    if markdown:
        responses[200] = {"content": {"text/markdown": {}}, "description": "Relatório em Markdown."}
    return responses


@contextmanager
def exclusive_run():
    if not pipeline_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Já existe uma execução em andamento.")
    try:
        yield
    finally:
        pipeline_lock.release()


@app.exception_handler(psycopg2.Error)
async def database_error(request: Request, exc: psycopg2.Error):
    if isinstance(exc, psycopg2.errors.UndefinedTable):
        detail = "Esquema ausente. Aplique sql/schema.sql no banco."
    elif isinstance(exc, psycopg2.OperationalError):
        detail = "Banco indisponível. Confira a configuração da conexão."
    else:
        detail = "Falha ao acessar os dados do catálogo."
    log.error("Erro PostgreSQL (%s, SQLSTATE %s)", type(exc).__name__, exc.pgcode)
    return JSONResponse(status_code=503, content={"detail": detail})


def import_products() -> int:
    try:
        return ingest.run()
    except (requests.RequestException, ingest.CatalogError) as exc:
        raise HTTPException(status_code=502, detail="Falha na coleta de produtos da Fake Store.") from exc


def generate_report() -> str:
    try:
        return analyze.run()
    except transform.EmptyCatalogError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except analyze.LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(static_dir / "index.html")


@app.get("/health", tags=["Sistema"], summary="Verificar se a API responde")
def health() -> Health:
    return Health(status="ok")


@app.get("/products", tags=["Produtos"], summary="Listar produtos importados", responses=errors())
def products() -> list[Product]:
    """Ordena por nota decrescente, avaliações decrescentes e ID; produtos sem nota ficam no fim."""
    return transform.order_by_rating(db.list_products())


@app.post(
    "/products/import", tags=["Produtos"], summary="Sincronizar catálogo da Fake Store", responses=errors(409, 502)
)
def synchronize_products() -> ImportResult:
    with exclusive_run():
        return ImportResult(imported=import_products())


@app.post(
    "/pipeline/run",
    tags=["Pipeline"],
    response_class=MarkdownResponse,
    summary="Executar o pipeline completo",
    responses=errors(409, 502, markdown=True),
)
def run_pipeline() -> str:
    """Sincroniza o catálogo e gera um relatório. Se a geração falhar, o catálogo importado é mantido."""
    with exclusive_run():
        import_products()
        return generate_report()


@app.get("/insights/metrics", tags=["Relatórios"], summary="Consultar métricas do catálogo", responses=errors())
def metrics() -> Metrics:
    return transform.transform(db.list_products())


@app.post(
    "/insights",
    tags=["Relatórios"],
    response_class=MarkdownResponse,
    summary="Gerar insights sobre o catálogo",
    responses=errors(409, 502, markdown=True),
)
def create_insights() -> str:
    """Gera, valida e salva um relatório. Um texto rejeitado pela validação responde HTTP 502."""
    with exclusive_run():
        return generate_report()


@app.get("/insights/history", tags=["Relatórios"], summary="Listar relatórios gerados", responses=errors())
def report_history() -> list[ReportEntry]:
    return db.list_reports()


@app.get(
    "/insights",
    tags=["Relatórios"],
    response_class=MarkdownResponse,
    summary="Consultar o último relatório",
    responses=errors(404, markdown=True),
)
@app.get(
    "/insights/history/{report_id}",
    tags=["Relatórios"],
    response_class=MarkdownResponse,
    summary="Consultar relatório pelo ID",
    responses=errors(404, markdown=True),
)
def get_insights(report_id: int | None = None) -> str:
    report = db.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Relatório não encontrado.")
    return report
