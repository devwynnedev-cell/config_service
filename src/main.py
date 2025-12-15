from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os

from .api.routes import router as config_router
from .services.auth import AuthService
from .utils.rate_limiter import RateLimiter
from .models.errors import AuthenticationError, AuthorizationError, RateLimitError

# Initialize services
auth_service = AuthService(
    secret_key=os.getenv("JWT_SECRET_KEY", "your-secret-key")  # Use environment variable in production
)
rate_limiter = RateLimiter()

app = FastAPI(
    title="Configuration Service",
    description="REST API for managing configuration settings",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    try:
        # Skip rate limiting for health check
        if request.url.path == "/health":
            return await call_next(request)
            
        client_ip = request.client.host
        await rate_limiter.check_rate_limit(client_ip)
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = rate_limiter.get_remaining_tokens(client_ip)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Limit"] = "100"
        
        return response
    except RateLimitError as e:
        return JSONResponse(
            status_code=429,
            content={
                "type": str(e.type),
                "title": e.title,
                "status": e.status,
                "detail": e.detail,
                "instance": e.instance
            },
            headers={"Retry-After": str(e.retry_after)}
        )

# Add authentication middleware
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    try:
        # Skip authentication for health check
        if request.url.path == "/health":
            return await call_next(request)
            
        response = await call_next(request)
        return response
    except (AuthenticationError, AuthorizationError) as e:
        return JSONResponse(
            status_code=e.status,
            content={
                "type": str(e.type),
                "title": e.title,
                "status": e.status,
                "detail": e.detail,
                "instance": e.instance
            }
        )

# Include routers
app.include_router(config_router, prefix="/config-service")

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "services": {
            "auth": "operational",
            "rate_limiter": "operational"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
