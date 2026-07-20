from fastapi import APIRouter

from sentinelops.api.routes.auth import router as auth_router
from sentinelops.api.routes.health import router as health_router
from sentinelops.api.routes.incidents import router as incidents_router
from sentinelops.api.routes.runbooks import router as runbooks_router

router = APIRouter()
router.include_router(health_router)
router.include_router(auth_router)
router.include_router(incidents_router)
router.include_router(runbooks_router)
