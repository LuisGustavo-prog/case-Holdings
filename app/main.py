from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.engine import Engine

from app.api.error_handlers import register_error_handlers
from app.api.routers.payments import router as payments_router
from app.core.config import Settings, get_settings
from app.database.init_db import init_db
from app.database.session import engine
from app.gateway.factory import create_gateway


def create_app(database_engine: Engine = engine, settings: Settings | None = None) -> FastAPI:
    current_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(database_engine)
        app.state.settings = current_settings
        app.state.gateway = create_gateway(current_settings)
        yield

    app = FastAPI(
        title="API de Cobranças Pix",
        description="API simples para criar, consultar, listar e cancelar cobranças Pix.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.include_router(payments_router)
    register_error_handlers(app)
    return app


app = create_app()
