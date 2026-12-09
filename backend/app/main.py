from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import APP_NAME, APP_VERSION, API_PREFIX, CORS_ORIGIN_REGEX, CORS_ORIGINS
from app.database import init_db
from app.routes import (
    comparison,
    dashboard,
    datasets,
    estimation,
    errors,
    health,
    history,
    interpolation,
    reports,
    visualization,
)
from app.utils.errors import AppError

TAGS_METADATA = [
    {"name": "health", "description": "Service health check"},
    {"name": "dashboard", "description": "Database-backed dashboard statistics"},
    {"name": "datasets", "description": "Dataset and measurement CRUD, sample data, CSV export"},
    {"name": "uploads", "description": "CSV and Excel dataset import"},
    {"name": "interpolation", "description": "Newton divided differences and Lagrange interpolation"},
    {"name": "estimation", "description": "Groundwater level estimation with saved calculations"},
    {"name": "comparison", "description": "Holdout validation and method comparison"},
    {"name": "visualization", "description": "Chart data for actual values, curves, and errors"},
    {"name": "reports", "description": "PDF and CSV report downloads"},
    {"name": "history", "description": "Saved calculation and comparison records"},
    {"name": "error-metrics", "description": "MAE, MSE, and RMSE calculation"},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Full-stack numerical platform for groundwater level estimation using Newton divided "
        "difference and Lagrange polynomial interpolation, with holdout validation and reporting."
    ),
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code, **exc.extra},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"detail": "Request validation failed.", "code": "request_validation_error", "errors": errors},
    )


@app.get("/", tags=["health"])
def root() -> dict:
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "docs": "/docs",
        "api": API_PREFIX,
    }


for router in (
    health.router,
    dashboard.router,
    datasets.router,
    datasets.upload_router,
    interpolation.router,
    estimation.router,
    comparison.router,
    visualization.router,
    reports.router,
    history.router,
    errors.router,
):
    app.include_router(router, prefix=API_PREFIX)
