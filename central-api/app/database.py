from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine
from app.config import settings


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(station)")).fetchall()]
            if cols and "cnpj" not in cols:
                conn.execute(text("ALTER TABLE station ADD COLUMN cnpj TEXT DEFAULT ''"))


def get_session():
    with Session(engine) as session:
        yield session
