from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.workers import router as workers_router
from app.api.v1.employers import router as employers_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.assignments import router as assignments_router
from app.api.v1.skills import router as skills_router


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(workers_router)
api_router.include_router(employers_router)
api_router.include_router(jobs_router)
api_router.include_router(assignments_router)
api_router.include_router(skills_router)