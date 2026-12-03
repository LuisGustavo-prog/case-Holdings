from pathlib import Path

from sqlalchemy.engine import Engine

from app.database.session import Base


def init_db(engine: Engine) -> None:
    database_path = engine.url.database
    if engine.url.get_backend_name() == "sqlite" and database_path not in (None, ":memory:"):
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)

    from app.database.models import payment  # noqa: F401

    Base.metadata.create_all(bind=engine)
