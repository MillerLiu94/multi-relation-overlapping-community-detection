"""FastAPI application setup and HTTP route mounting."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .http.routes import router
from .http.history_routes import router as history_router
from .http.relationship_analysis_routes import router as analysis_router
from .http.community_experiment_routes import router as experiment_router
from .http.handoff_routes import router as handoff_router
from .http.inference_routes import router as inference_router
from .http.formal_weight_experiment_routes import router as formal_weight_experiment_router
from .http.interaction_data_routes import router as interaction_data_router

app = FastAPI(title="大學知識結構研究資料工具")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(history_router)
app.include_router(analysis_router)
app.include_router(experiment_router)
app.include_router(handoff_router)
app.include_router(inference_router)
app.include_router(formal_weight_experiment_router)
app.include_router(interaction_data_router)


@app.on_event("startup")
def recover_jobs():
    from .http.routes import store
    from .lattices.registry import queue_for
    from .ontology.inference_jobs import recover_interrupted
    queue_for(store)
    recover_interrupted(store)
