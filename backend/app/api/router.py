"""Centralized API v1 router registration."""

from fastapi import APIRouter

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.guest import router as guest_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.providers import router as providers_router
from app.api.v1.endpoints.trips import router as trips_router

api_router = APIRouter()
api_router.include_router(admin_router)
api_router.include_router(auth_router)
api_router.include_router(guest_router)
api_router.include_router(health_router)
api_router.include_router(providers_router)
api_router.include_router(trips_router)
