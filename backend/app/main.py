import logging
import os
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import customers, dashboard, orders, products
from app.database.session import Base, engine

logger = logging.getLogger(__name__)

# Always allowed (even if Render has CORS_ORIGINS unset or empty).
BUILTIN_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "https://inventory-order-management-system-three-alpha.vercel.app",
]


def get_cors_origins() -> list[str]:
    """Merge built-in origins with CORS_ORIGINS (comma-separated)."""
    # On Render, CORS_ORIGINS="" is still "set" and must not wipe allowed origins.
    raw = (os.getenv("CORS_ORIGINS") or "").strip()
    merged: list[str] = list(BUILTIN_CORS_ORIGINS)
    seen = set(merged)

    for part in raw.split(","):
        origin = part.strip().rstrip("/")
        if origin and origin not in seen:
            seen.add(origin)
            merged.append(origin)

    return merged


app = FastAPI(
    title="Inventory & Order Management API",
    description="REST API for products, customers, and orders",
    version="1.0.0",
)

cors_origins = get_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products.router)
app.include_router(customers.router)
app.include_router(orders.router)
app.include_router(dashboard.router)


def init_db(max_retries: int = 30, delay: float = 2.0):
    for attempt in range(max_retries):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception:
            if attempt == max_retries - 1:
                raise
            time.sleep(delay)


@app.on_event("startup")
def on_startup():
    logger.info("CORS allow_origins: %s", cors_origins)
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}
