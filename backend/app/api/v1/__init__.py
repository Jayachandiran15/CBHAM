from fastapi import APIRouter

from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.bias import router as bias_router
from app.api.v1.experiments import router as experiments_router
from app.api.v1.graph import router as graph_router
from app.api.v1.hallucinations import router as hallucinations_router
from app.api.v1.llm import router as llm_router
from app.api.v1.prompts import router as prompts_router
from app.api.v1.reports import router as reports_router

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(llm_router)
api_v1_router.include_router(prompts_router)
api_v1_router.include_router(hallucinations_router)
api_v1_router.include_router(bias_router)
api_v1_router.include_router(experiments_router)
api_v1_router.include_router(graph_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(reports_router)
