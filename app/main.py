"""
FastAPI application main entry point
"""
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import socketio
from contextlib import asynccontextmanager
import os
import threading
import tempfile
import time
import webbrowser

from app.db import init_db, AsyncSessionLocal
from app.routers import feedback, analytics
from app.routers import auth as auth_router
from app.sockets.events import sio
from app.services.auth_service import ensure_admin_user, get_secret_key
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    logger.info("Starting application...")
    
    # Validate SECRET_KEY on startup
    try:
        secret_key = get_secret_key()
        logger.info("SECRET_KEY validated successfully")
    except RuntimeError as e:
        logger.error(f"SECRET_KEY validation failed: {e}")
        raise
    
    # Initialize database
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully")

    # Seed initial admin user if provided via env and no users exist
    try:
        admin_email = os.getenv("ADMIN_EMAIL")
        admin_password = os.getenv("ADMIN_PASSWORD")
        if admin_email and admin_password:
            async with AsyncSessionLocal() as seed_session:
                await ensure_admin_user(seed_session, admin_email, admin_password)
                print("Admin bootstrap checked")
        else:
            print("Admin bootstrap skipped (set ADMIN_EMAIL and ADMIN_PASSWORD to enable)")
    except Exception as e:
        print(f"Admin bootstrap error: {e}")

    # Optionally auto-open default browser to frontend once
    try:
        if os.getenv("AUTO_OPEN_BROWSER", "1") == "1":
            lock_path = os.path.join(tempfile.gettempdir(), "mfap_browser_open.lock")
            should_open = True
            if os.path.exists(lock_path):
                try:
                    last_mtime = os.path.getmtime(lock_path)
                    if (time.time() - last_mtime) < 120:
                        should_open = False
                except Exception:
                    pass
            if should_open:
                try:
                    with open(lock_path, "w", encoding="utf-8") as f:
                        f.write(str(time.time()))
                except Exception:
                    pass

                port = os.environ.get("PORT", "8000")
                url = f"http://localhost:{port}/"
                threading.Timer(1.0, lambda: webbrowser.open(url)).start()
                print(f"Opening browser at {url} ...")
    except Exception as e:
        print(f"Auto-open browser skipped: {e}")
    
    yield
    
    # Shutdown
    print("Shutting down...")

# Create FastAPI app
app = FastAPI(
    title="Medical Feedback Analysis Platform",
    description="Backend API for analyzing medical feedback using Gemini AI",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000"
).split(",")
ALLOWED_ORIGINS = [origin.strip() for origin in ALLOWED_ORIGINS if origin.strip()]

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
if ENVIRONMENT == "development":
    localhost_variants = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    for variant in localhost_variants:
        if variant not in ALLOWED_ORIGINS:
            ALLOWED_ORIGINS.append(variant)

if not ALLOWED_ORIGINS:
    raise RuntimeError(
        "ALLOWED_ORIGINS must be set in production. "
        "Example: ALLOWED_ORIGINS=https://yourdomain.com"
    )

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time"],
    max_age=3600,
)

# Security middleware
from app.middleware.security import (
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware
)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "60")),
    requests_per_hour=int(os.getenv("RATE_LIMIT_PER_HOUR", "1000"))
)

# Include routers
app.include_router(feedback.router)
app.include_router(analytics.router)
app.include_router(auth_router.router)

# Serve frontend static files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/staff", include_in_schema=False)
    async def serve_staff_login():
        staff_path = os.path.join(frontend_path, "staff_login.html")
        if os.path.exists(staff_path):
            return FileResponse(staff_path)
        return {"message": "Staff login page not found"}

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        index_path = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"message": "Medical Feedback Analysis Platform API", "version": "1.0.0", "docs": "/docs"}

    @app.get("/favicon.ico", include_in_schema=False)
    async def serve_favicon():
        icon_path = os.path.join(frontend_path, "favicon.ico")
        if os.path.exists(icon_path):
            return FileResponse(icon_path)
        return Response(status_code=204)
else:
    @app.get("/")
    async def root():
        return {"message": "Medical Feedback Analysis Platform API", "version": "1.0.0", "docs": "/docs"}

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Create ASGI application with Socket.IO
asgi_app = socketio.ASGIApp(sio, app)

# Export the ASGI app
__all__ = ["app", "asgi_app"]

# Run the app
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))  # Railway PORT environment variable
    uvicorn.run(
        "app.main:asgi_app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
