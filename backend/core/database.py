import os
import time
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

for _env_path in (
    Path(__file__).resolve().parents[2] / ".env",
    Path(__file__).resolve().parents[1] / ".env",
):
    if _env_path.is_file():
        load_dotenv(_env_path)
        break

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/research",
)
BASE_DIR = Path(__file__).resolve().parents[1]
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
MAX_PAGES = int(os.getenv("MAX_PAGES", "8"))
MAX_UPLOAD_BYTES = 20 * 1024 * 1024

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    last_error = None
    for _ in range(30):
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            last_error = None
            break
        except Exception as error:
            last_error = error
            time.sleep(1)
    if last_error:
        raise last_error
    from model.analysis import ResearchAnalysis  # noqa: F401
    from model.paper import Paper, PaperChunk  # noqa: F401
    from model.user import User  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE papers ADD COLUMN IF NOT EXISTS language VARCHAR(8) DEFAULT 'ko'"))
        connection.execute(text("ALTER TABLE papers ADD COLUMN IF NOT EXISTS summary JSON"))
        connection.execute(text("UPDATE papers SET language = 'ko' WHERE language IS NULL"))
        connection.execute(text("UPDATE papers SET summary = '{}'::json WHERE summary IS NULL"))
        connection.execute(text("ALTER TABLE paper_chunks ADD COLUMN IF NOT EXISTS language VARCHAR(8) DEFAULT 'ko'"))
        connection.execute(text("UPDATE paper_chunks SET language = 'ko' WHERE language IS NULL"))
        connection.execute(text("ALTER TABLE users DROP COLUMN IF EXISTS name"))
