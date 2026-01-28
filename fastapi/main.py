"""
FastAPI Application for Custom GPT Platform
-------------------------------------------
Main entry point for the FastAPI application with API endpoints, 
middleware configuration, and error handling.
"""

import os
import logging
from fastapi import FastAPI, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from .routers import assistants, chat
from .database import db
from .bedrock_client import bedrock_client
from .models import BaseResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Create FastAPI application
app = FastAPI(
    title="Custom GPT Platform",
    description="A platform for creating and managing custom AI assistants using AWS Bedrock Claude 3.5 Sonnet",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configure CORS
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (CSS, JavaScript, images)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Configure templates
templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(assistants.router)
app.include_router(chat.router)

# ==================== Health Check ====================

@app.get("/health", response_model=BaseResponse)
async def health_check():
    """Health check endpoint to verify system status"""
    try:
        logger.info("Health check requested")
        
        # Check database connection
        db.client.admin.command('ping')
        
        # Check Bedrock connection (simple test)
        # We'll use a simple conversation to test Bedrock
        test_response = bedrock_client.chat_completion(
            system_prompt="You are a helpful assistant. Respond with 'OK' if you're working properly.",
            messages=[{"role": "user", "content": "Are you working properly?"}],
            temperature=0.0,
            max_tokens=10,
            stream=False
        )
        
        if "OK" in test_response["text"]:
            logger.info("Health check passed")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "success": True,
                    "message": "System is healthy and operational",
                    "data": {
                        "database": "connected",
                        "bedrock": "connected",
                        "model": bedrock_client._get_model_id()
                    }
                }
            )
        else:
            raise Exception("Bedrock response is not as expected")
            
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "success": False,
                "message": f"System is unhealthy: {str(e)}",
                "data": {
                    "database": "connected" if hasattr(db, 'client') else "disconnected",
                    "bedrock": "connected" if hasattr(bedrock_client, 'client') else "disconnected"
                }
            }
        )

# ==================== Root Endpoint ====================

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "success": True,
            "message": "Custom GPT Platform API",
            "data": {
                "title": "Custom GPT Platform",
                "version": "1.0.0",
                "description": "API for creating and managing custom AI assistants using AWS Bedrock Claude 3.5 Sonnet",
                "docs": "/docs",
                "redoc": "/redoc"
            }
        }
    )

# ==================== Error Handling ====================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    logger.error(f"HTTP error {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "data": None
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Custom general exception handler"""
    logger.error(f"Internal server error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": f"Internal server error: {str(exc)}",
            "data": None
        }
    )

@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Custom ValueError handler"""
    logger.error(f"Value error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "success": False,
            "message": str(exc),
            "data": None
        }
    )

# ==================== Rate Limiting ====================

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Simple rate limiting middleware"""
    # This is a placeholder for rate limiting
    # In production, use a proper rate limiting library like slowapi
    
    # Allow all requests for development
    if "X-Forwarded-For" in request.headers:
        logger.warning("Rate limiting not implemented in development")
        
    response = await call_next(request)
    return response

# ==================== Application Startup ====================

@app.on_event("startup")
async def startup_event():
    """Application startup event"""
    logger.info("Starting Custom GPT Platform")
    
    # Verify database connection
    try:
        db.client.admin.command('ping')
        logger.info("Database connection verified")
    except Exception as e:
        logger.critical(f"Failed to connect to database: {e}")
        raise
        
    # Verify Bedrock connection
    try:
        model_id = bedrock_client._get_model_id()
        logger.info(f"Bedrock client initialized with model: {model_id}")
    except Exception as e:
        logger.critical(f"Failed to initialize Bedrock client: {e}")
        raise
        
    logger.info("Application startup completed")

# ==================== Application Shutdown ====================

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event"""
    logger.info("Shutting down Custom GPT Platform")
    
    # Close database connection
    if hasattr(db, 'close'):
        db.close()
        logger.info("Database connection closed")
        
    logger.info("Application shutdown completed")

# ==================== Run Application ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )