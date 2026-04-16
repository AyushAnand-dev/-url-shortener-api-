from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from contextlib import asynccontextmanager
import redis.asyncio as redis

from app.config import get_settings
from app.core.database import engine, Base
from app.api.routes import urls, auth
from app.services.url_service import URLService

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    app.state.redis = redis.from_url(settings.redis_url, decode_responses=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await app.state.redis.close()


app = FastAPI(
    title="URL Shortener API",
    description="A high-performance URL shortening service with analytics",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(urls.router, prefix="/api/v1", tags=["URLs"])


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint - API information."""
    return {
        "name": "URL Shortener API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/{short_code}")
async def redirect_to_url(short_code: str, request: Request):
    """Redirect short URL to original URL and track analytics."""
    url_service = URLService(request.app.state.redis)

    original_url = await url_service.get_url(short_code)
    if not original_url:
        return JSONResponse(
            status_code=404,
            content={"detail": "URL not found"}
        )

    # Track click asynchronously
    await url_service.track_click(
        short_code=short_code,
        user_agent=request.headers.get("user-agent", ""),
        ip_address=request.client.host if request.client else "unknown",
        referrer=request.headers.get("referer", ""),
    )

    return RedirectResponse(url=original_url, status_code=307)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
