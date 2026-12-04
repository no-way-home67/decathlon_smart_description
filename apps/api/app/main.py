import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import DATA_DIR
from app.core.errors import ConflictError, EntityNotFoundError, InvalidOperationError
from app.repositories.json_store import JsonDataError, JsonFileStore
from app.services.products import PRODUCT_FILES, ProductDataError, read_product_source


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    store = JsonFileStore(DATA_DIR)
    store.initialize()
    for product_id in PRODUCT_FILES:
        read_product_source(store.products_dir, product_id)
    application.state.data_store = store
    yield


app = FastAPI(
    title="Smart Description API",
    description="Product, user, review, cart, and order APIs backed by local JSON files.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(EntityNotFoundError)
async def not_found_handler(
    request: Request,
    error: EntityNotFoundError,
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(ConflictError)
async def conflict_handler(
    request: Request,
    error: ConflictError,
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(InvalidOperationError)
async def invalid_operation_handler(
    request: Request,
    error: InvalidOperationError,
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(JsonDataError)
async def json_data_error_handler(
    request: Request,
    error: JsonDataError,
) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": "JSON data files are unavailable."},
    )


@app.exception_handler(ProductDataError)
async def product_data_error_handler(
    request: Request,
    error: ProductDataError,
) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": "Product catalog data is unavailable."},
    )


allowed_origins = ["http://localhost:4173", "http://localhost:5173"]
web_origin = os.environ.get("WEB_ORIGIN", "").strip().rstrip("/")
if web_origin:
    allowed_origins.append(web_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
