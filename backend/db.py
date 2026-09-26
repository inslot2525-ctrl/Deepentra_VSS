"""SQLite engine + session helper. Owner: Aditya."""
from sqlmodel import SQLModel, Session, create_engine

DB_URL = "sqlite:///avlokan.db"
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})


def init_db():
    import models  # noqa: F401  (registers tables)
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
