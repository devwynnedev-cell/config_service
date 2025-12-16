import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
from fastapi import HTTPException

from models.errors import RateLimitError

class RateLimiter:
    """Simple in-memory rate limiter"""
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests: Dict[str, List[datetime]] = {}

    async def check_rate_limit(self, client_id: str):
        """Check if client has exceeded rate limit"""
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=1)

        # Initialize or clean old requests
        if client_id not in self.requests:
            self.requests[client_id] = []
        else:
            self.requests[client_id] = [
                req_time for req_time in self.requests[client_id]
                if req_time > window_start
            ]

        # Check rate limit
        if len(self.requests[client_id]) >= self.requests_per_minute:
            raise RateLimitError("Rate limit exceeded")

        # Add new request
        self.requests[client_id].append(now)
