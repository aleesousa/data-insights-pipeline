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


class MarkdownResponse(Response):
    media_type = "text/markdown"


app = FastAPI(title="Data Insights Pipeline")
static_dir = PROJECT_DIR / "src" / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")
pipeline_lock = Lock()
log = logging.getLogger(__name__)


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
    except analyze.OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(static_dir / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/products", summary="Listar produtos importados")
def products():
    return transform.order_by_rating(db.list_products())


@app.post("/products/import", summary="Sincronizar catálogo da Fake Store")
def synchronize_products():
    with exclusive_run():
        return {"imported": import_products()}


@app.post("/pipeline/run", response_class=MarkdownResponse, summary="Executar o pipeline completo")
def run_pipeline() -> str:
    with exclusive_run():
        import_products()
        return generate_report()


@app.get("/insights/metrics", summary="Consultar métricas do catálogo")
def metrics():
    return transform.transform(db.list_products())


@app.post("/insights", response_class=MarkdownResponse, summary="Gerar insights sobre o catálogo")
def create_insights() -> str:
    with exclusive_run():
        return generate_report()


@app.get("/insights/history", summary="Listar relatórios gerados")
def report_history():
    return db.list_reports()


@app.get("/insights", response_class=MarkdownResponse, summary="Consultar o último relatório")
@app.get("/insights/history/{report_id}", response_class=MarkdownResponse, summary="Consultar relatório pelo ID")
def get_insights(report_id: int | None = None) -> str:
    report = db.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Relatório não encontrado.")
    return report
