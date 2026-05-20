from sqlmodel import create_engine, Session, SQLModel
from .settings import settings

engine = create_engine(settings.db_url, echo=False, pool_pre_ping=True)

def init_db():
    mode = (getattr(settings, "DB_SCHEMA_MODE", "migrate") or "migrate").lower().strip()
    # Dev convenience only. For production use Alembic migrations.
    if mode in ("create", "create_all", "dev-create"):
        SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
