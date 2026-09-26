"""SQLite engine + session helper. Owner: Aditya."""
import os

from sqlmodel import SQLModel, Session, create_engine, select

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avlokan.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})


def init_db():
    import models  # noqa: F401  (registers tables)
    SQLModel.metadata.create_all(engine)
    import flags
    with Session(engine) as s:
        if s.exec(select(models.Student)).first() is None:
            import seed
            seed.seed(s)
        flags.recompute_all(s)          # flags always reflect the current data (dismissals are preserved)


def get_session():
    with Session(engine) as session:
        yield session
