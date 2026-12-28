from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect

from app.api.v1 import api_v1_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal, check_db_connection, engine

configure_logging("DEBUG" if settings.DEBUG else "INFO")
logger = get_logger("cbham.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("CBHAM API starting", extra={"env": settings.APP_ENV})
    try:
        if check_db_connection():
            inspector = inspect(engine)
            if inspector.has_table("roles") and inspector.has_table("models"):
                with SessionLocal() as db:
                    seed_reference_data(db, commit=True)
                logger.info(
                    "Database connected and reference data verified",
                    extra={"supabase": settings.is_supabase_configured},
                )
            else:
                logger.warning("Database connected but Alembic migrations have not been applied yet.")
    except Exception as exc:
        logger.warning("Database unavailable at startup", extra={"error": str(exc)})
    yield
    logger.info("CBHAM API shutting down")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    redoc_url=f"{settings.API_V1_PREFIX}/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["System"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": f"{settings.API_V1_PREFIX}/docs",
    }


@app.get(f"{settings.API_V1_PREFIX}/health", tags=["System"])
async def health_check():
    return {
        "status": "ok",
        "service": "cbham-backend",
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get(f"{settings.API_V1_PREFIX}/health/dependencies", tags=["System"])
async def health_dependencies():
    db_ok = False
    db_detail = "ok"
    try:
        db_ok = check_db_connection()
    except Exception as exc:
        db_detail = str(exc)

    neo4j_ok = False
    try:
        from app.graph import graph_service

        neo4j_ok = graph_service.is_available()
    except Exception:
        neo4j_ok = False

    redis_ok = False
    try:
        import redis

        r = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1.0)
        redis_ok = bool(r.ping())
    except Exception:
        redis_ok = False

    return {
        "database": {
            "connected": db_ok,
            "provider": "supabase_postgres" if settings.is_supabase_configured else "postgresql",
            "detail": "connected" if db_ok else db_detail,
        },
        "qdrant": {
            "mode": "remote" if settings.QDRANT_URL else "local_embedded",
            "collection": settings.QDRANT_COLLECTION,
        },
        "neo4j": {"connected": neo4j_ok},
        "redis": {"connected": redis_ok},
    }
