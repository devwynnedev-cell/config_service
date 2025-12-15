import time
from typing import Dict, Tuple
import asyncio
from fastapi import HTTPException

from ..models.errors import RateLimitError

class TokenBucket:
    """Token bucket for rate limiting"""
    
    def __init__(self, rate: float, capacity: int):
        """
        Initialize token bucket
        
        Args:
            rate: Token refill rate per second
            capacity: Maximum number of tokens
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()
        self._lock = asyncio.Lock()

    async def _refill(self):
        """Refill tokens based on elapsed time"""
        now = time.time()
        elapsed = now - self.last_update
        new_tokens = elapsed * self.rate
        self.tokens = min(self.capacity, self.tokens + new_tokens)
        self.last_update = now

    async def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            bool: True if tokens were consumed, False otherwise
        """
        async with self._lock:
            await self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

class RateLimiter:
    """Rate limiter using token bucket algorithm"""
    
    def __init__(self, requests_per_minute: int = 100):
        """
        Initialize rate limiter
        
        Args:
            requests_per_minute: Maximum requests allowed per minute
        """
        self.rate = requests_per_minute / 60.0  # Convert to requests per second
        self.buckets: Dict[str, TokenBucket] = {}
        self._lock = asyncio.Lock()

    async def _get_bucket(self, key: str) -> TokenBucket:
        """Get or create token bucket for key"""
        async with self._lock:
            if key not in self.buckets:
                self.buckets[key] = TokenBucket(self.rate, self.rate * 60)
            return self.buckets[key]

    async def check_rate_limit(self, ip_address: str):
        """
        Check if request is within rate limit
        
        Args:
            ip_address: IP address to check
            
        Raises:
            RateLimitError: If rate limit is exceeded
        """
        bucket = await self._get_bucket(ip_address)
        if not await bucket.consume():
            retry_after = int(60 - time.time() % 60)  # Time until next minute
            raise RateLimitError(
                detail="Rate limit exceeded. Please try again later.",
                instance="/rate-limit",
                retry_after=retry_after
            )

    def get_remaining_tokens(self, ip_address: str) -> int:
        """Get remaining tokens for IP address"""
        bucket = self.buckets.get(ip_address)
        if bucket:
            return int(bucket.tokens)
        return int(self.rate * 60)  # Return max tokens if bucket doesn't exist
