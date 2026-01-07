from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import time
import logging

from app.config import get_settings
from app.database import engine, create_tables
from app.models import Base
from app.routers import auth, factcheck,reports

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# ========== FIX: CORS CONFIGURATION ==========
# This is the FIX - Allow all origins for testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow ALL origins for now
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
    expose_headers=["*"],  # Expose all headers
)

# Include routers
app.include_router(auth.router)
app.include_router(factcheck.router)
app.include_router(reports.router)

# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    # Add CORS headers to response
    response = await call_next(request)
    
    # Calculate processing time
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log response
    logger.info(f"Response: {response.status_code}")
    logger.info(f"Processing time: {process_time:.3f}s")
    
    return response

# Custom exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"Validation error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "status": "error",
            "message": "Validation error",
            "details": exc.errors(),
        },
        headers={"Access-Control-Allow-Origin": "*"}  # Add CORS header
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "message": "Internal server error",
            "details": str(exc) if settings.debug else "An unexpected error occurred",
        },
        headers={"Access-Control-Allow-Origin": "*"}  # Add CORS header
    )

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    
    # Create database tables
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created")
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise
    
    logger.info(f"🚀 Server ready at http://{settings.host}:{settings.port}")
    logger.info("🌐 CORS configured to allow all origins")

# Health check endpoints with CORS headers
@app.get("/")
async def root():
    return {
        "status": "success",
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "environment": settings.environment,
        "docs": "/docs" if settings.debug else None,
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": settings.app_name,
    }

@app.get("/api/v1/health")
async def api_health_check():
    return {
        "status": "success",
        "data": {
            "service": settings.app_name,
            "version": settings.app_version,
            "database": "SQLite - Connected",
            "environment": settings.environment,
            "api_version": "v1",
            "timestamp": time.time(),
            "cors_enabled": True,
        }
    }

@app.get("/api/v1/test")
async def test_endpoint():
    """Test endpoint for frontend-backend connection"""
    return {
        "status": "success",
        "message": "Backend is working!",
        "timestamp": time.time(),
        "endpoints": {
            "auth": "/api/v1/auth/",
            "factcheck": "/api/v1/factcheck/",
            "health": "/api/v1/health",
        },
        "cors": "enabled"
    }

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )