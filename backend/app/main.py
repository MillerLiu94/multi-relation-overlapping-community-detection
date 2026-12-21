"""FastAPI application setup and HTTP route mounting."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .datasets.store import DatasetStore
from .http.datasets_routes import router as datasets_router
from .http.errors import install_error_handlers
from .http.formal_weight_experiment_routes import router as formal_weight_experiment_router
from .http.handoff_routes import router as handoff_router
from .http.history_routes import router as history_router
from .http.inference_routes import router as inference_router
from .http.interaction_data_routes import router as interaction_data_router
from .http.relationship_analysis_routes import router as analysis_router
from .http.rules_routes import router as rules_router
from .http.validation_routes import router as validation_router
from .inference.jobs import recover_interrupted

ROUTERS = (datasets_router, rules_router, validation_router, history_router,
           analysis_router, handoff_router, inference_router,
           formal_weight_experiment_router, interaction_data_router)


def create_app(store: DatasetStore | None = None) -> FastAPI:
    selected_store = store or DatasetStore()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        recover_interrupted(app.state.store)
        yield

    app = FastAPI(title="大學知識結構研究資料工具", lifespan=lifespan)
    app.state.store = selected_store
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(app)
    for registered in ROUTERS:
        app.include_router(registered)
    return app


app = create_app()
