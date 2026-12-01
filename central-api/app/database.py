from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine
from app.config import settings


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def _ensure_sqlite_columns(conn, table_name: str, new_columns: dict[str, str]) -> None:
    rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
    if not rows:
        return
    existing = {r[1] for r in rows}
    for col_name, col_def in new_columns.items():
        if col_name not in existing:
            conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as conn:
            _ensure_sqlite_columns(
                conn,
                "station",
                {
                    "cnpj": "TEXT DEFAULT ''",
                    "isp_name": "TEXT DEFAULT 'Brisanet Fibra'",
                    "has_backup_link": "INTEGER DEFAULT 0",
                    "internet_online": "INTEGER DEFAULT 1",
                    "wan_latency_ms": "REAL DEFAULT 18.0",
                    "public_ip": "TEXT DEFAULT ''",
                    "agent_linked": "INTEGER DEFAULT 0",
                },
            )
            _ensure_sqlite_columns(
                conn,
                "stationcomputer",
                {
                    "anydesk_id": "TEXT DEFAULT ''",
                    "anydesk_status": "TEXT DEFAULT 'ONLINE'",
                    "rustdesk_id": "TEXT DEFAULT ''",
                    "rustdesk_status": "TEXT DEFAULT 'ONLINE'",
                    "remote_alias": "TEXT DEFAULT ''",
                },
            )


def get_session():
    with Session(engine) as session:
        yield session
