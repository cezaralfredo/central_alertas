import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.auth_routes import auth_router
from app.api.routes import edge_router, router
from app.config import settings
from app.database import engine, init_db
from app.services.seed import seed_initial_data
from app.services.watchdog import background_watchdog_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        seed_initial_data(session)
    watchdog_task = asyncio.create_task(background_watchdog_loop())
    try:
        yield
    finally:
        watchdog_task.cancel()


app = FastAPI(
    title="QOS Tec — Central NOC & Agentes de IA (Postos de Combustíveis)",
    version="0.3.0",
    description="API multi-posto com Autenticação JWT, Watchdog de Silêncio 24h, Triagem IA (Multi-LLM) e MCP.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(edge_router)
app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "qostec-central-api"}
