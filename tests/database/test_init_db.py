from sqlalchemy import create_engine, inspect

from app.database.init_db import init_db


def test_init_db_creates_missing_directory_file_and_payments_table(tmp_path):
    database_path = tmp_path / "new" / "folder" / "payments.db"
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")

    init_db(engine)

    assert database_path.is_file()
    assert "payments" in inspect(engine).get_table_names()
    init_db(engine)
    assert "payments" in inspect(engine).get_table_names()
    engine.dispose()
