import pytest
import asyncio
import time
from src.utils.rate_limiter import RateLimiter, TokenBucket
from src.models.errors import RateLimitError

@pytest.fixture
def rate_limiter():
    """Create a rate limiter with test configuration"""
    return RateLimiter(requests_per_minute=60)  # 1 request per second for easier testing

@pytest.fixture
def test_ip():
    """Test IP address"""
    return "192.168.1.1"

async def test_rate_limiter_allows_requests_within_limit(rate_limiter, test_ip):
    """Test that requests within rate limit are allowed"""
    # Should allow 60 requests in the first minute
    for _ in range(60):
        await rate_limiter.check_rate_limit(test_ip)
    
    remaining = rate_limiter.get_remaining_tokens(test_ip)
    assert remaining == 0

async def test_rate_limiter_blocks_excess_requests(rate_limiter, test_ip):
    """Test that requests exceeding rate limit are blocked"""
    # Use up all tokens
    for _ in range(60):
        await rate_limiter.check_rate_limit(test_ip)
    
    # Next request should fail
    with pytest.raises(RateLimitError) as exc:
        await rate_limiter.check_rate_limit(test_ip)
    
    assert exc.value.status == 429
    assert "Rate limit exceeded" in exc.value.detail
    assert hasattr(exc.value, "retry_after")

async def test_rate_limiter_token_refill(rate_limiter, test_ip):
    """Test that tokens are refilled over time"""
    # Use some tokens
    for _ in range(30):
        await rate_limiter.check_rate_limit(test_ip)
    
    # Wait for 1 second (should get 1 token back)
    await asyncio.sleep(1)
    
    # Should have at least 1 new token
    remaining = rate_limiter.get_remaining_tokens(test_ip)
    assert remaining >= 1

async def test_rate_limiter_handles_multiple_ips(rate_limiter):
    """Test that rate limiting works independently for different IPs"""
    ip1 = "192.168.1.1"
    ip2 = "192.168.1.2"
    
    # Use up all tokens for ip1
    for _ in range(60):
        await rate_limiter.check_rate_limit(ip1)
    
    # ip2 should still be able to make requests
    await rate_limiter.check_rate_limit(ip2)
    remaining = rate_limiter.get_remaining_tokens(ip2)
    assert remaining == 59

async def test_rate_limiter_concurrent_requests(rate_limiter, test_ip):
    """Test handling of concurrent requests"""
    async def make_request():
        await rate_limiter.check_rate_limit(test_ip)
    
    # Try to make 100 concurrent requests
    tasks = [make_request() for _ in range(100)]
    
    # Some should succeed, some should fail
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    successes = sum(1 for r in results if not isinstance(r, Exception))
    failures = sum(1 for r in results if isinstance(r, RateLimitError))
    
    assert successes == 60  # Should allow exactly 60 requests
    assert failures == 40   # Should block the rest

async def test_token_bucket_initialization():
    """Test token bucket initialization"""
    bucket = TokenBucket(rate=1.0, capacity=60)
    assert bucket.tokens == 60
    assert bucket.rate == 1.0
    assert bucket.capacity == 60

async def test_token_bucket_refill():
    """Test token bucket refill mechanism"""
    bucket = TokenBucket(rate=1.0, capacity=60)
    
    # Use some tokens
    assert await bucket.consume(30)
    assert bucket.tokens == 30
    
    # Wait for refill
    bucket.last_update = time.time() - 10  # Simulate 10 seconds passing
    await bucket._refill()
    
    # Should have refilled 10 tokens
    assert 39 <= bucket.tokens <= 40  # Allow for small floating point differences

async def test_token_bucket_concurrent_access():
    """Test concurrent access to token bucket"""
    bucket = TokenBucket(rate=1.0, capacity=60)
    
    async def consume_token():
        return await bucket.consume()
    
    # Try to consume 100 tokens concurrently
    tasks = [consume_token() for _ in range(100)]
    results = await asyncio.gather(*tasks)
    
    # Should have exactly 60 successful consumptions
    assert sum(results) == 60

async def test_get_remaining_tokens_new_ip(rate_limiter):
    """Test getting remaining tokens for new IP"""
    new_ip = "192.168.1.100"
    remaining = rate_limiter.get_remaining_tokens(new_ip)
    assert remaining == 60  # Should return max tokens for new IP

async def test_rate_limiter_retry_after(rate_limiter, test_ip):
    """Test retry-after value in rate limit error"""
    # Use up all tokens
    for _ in range(60):
        await rate_limiter.check_rate_limit(test_ip)
    
    # Next request should fail with retry-after header
    with pytest.raises(RateLimitError) as exc:
        await rate_limiter.check_rate_limit(test_ip)
    
    assert exc.value.retry_after > 0
    assert exc.value.retry_after <= 60  # Should be at most 60 seconds
