"""Centralized API v1 router registration."""

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.providers import router as providers_router
from app.api.v1.endpoints.trips import router as trips_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(providers_router)
api_router.include_router(trips_router)
