from app.routers.ipos import router as ipos_router
from app.routers.analysis import router as analysis_router
from app.routers.insights import router as insights_router
from app.routers.history import router as history_router

__all__ = [
    "ipos_router",
    "analysis_router",
    "insights_router",
    "history_router",
]