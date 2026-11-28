from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.routes import router
from app.config import settings
from app.database import engine, init_db
from app.services.seed import seed_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        seed_initial_data(session)
    yield


app = FastAPI(
    title="QOS Tec — Central NOC & Agentes de IA (Postos de Combustíveis)",
    version="0.1.0",
    description="API multi-posto para monitoramento em 3 camadas, triagem com Agentes de IA (Multi-LLM) e ações assistidas via MCP.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "qostec-central-api"}
