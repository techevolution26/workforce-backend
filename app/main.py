from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.exception_handlers import register_exception_handlers

app = FastAPI(
    title="Workforce Marketplace API",
    version="1.0.0",
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root():
    return {"message": "Workforce Marketplace API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/debug/routes")
def debug_routes():
    return [
        {
            "path": route.path,
            "name": route.name,
            "methods": sorted(list(route.methods or [])),
        }
        for route in app.routes
    ]