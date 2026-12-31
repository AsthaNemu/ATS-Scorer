
from fastapi import APIRouter

from backend.api.routes.resume import router as resume_router
from backend.api.routes.jd import router as jd_router
from backend.api.routes.auth import router as auth_router
from backend.api.routes.analysis import router as analysis_router
from backend.api.routes.history import router as history_router
router = APIRouter(prefix="/api")
router.include_router(resume_router)
router.include_router(jd_router)
router.include_router(auth_router)
router.include_router(analysis_router)
router.include_router(history_router)
