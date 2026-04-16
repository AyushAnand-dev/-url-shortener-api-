from typing import Tuple
import time

from app.config import get_settings

settings = get_settings()


class RateLimiter:
    """Token bucket rate limiter using Redis."""

    def __init__(self, redis_client):
        self.redis = redis_client
        self.max_requests = settings.rate_limit_requests
        self.window = settings.rate_limit_window

    async def is_allowed(self, identifier: str) -> Tuple[bool, dict]:
        """
        Check if request is allowed under rate limit.

        Args:
            identifier: Unique identifier (user_id or IP address)

        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        key = f"rate_limit:{identifier}"
        current_time = int(time.time())
        window_start = current_time - self.window

        # Use Redis pipeline for atomic operations
        pipe = self.redis.pipeline()

        # Remove old entries
        pipe.zremrangebyscore(key, 0, window_start)

        # Count current requests
        pipe.zcard(key)

        # Add current request
        pipe.zadd(key, {str(current_time): current_time})

        # Set expiry
        pipe.expire(key, self.window)

        results = await pipe.execute()
        request_count = results[1]

        remaining = max(0, self.max_requests - request_count - 1)
        reset_time = current_time + self.window

        rate_limit_info = {
            "limit": self.max_requests,
            "remaining": remaining,
            "reset": reset_time,
        }

        return request_count < self.max_requests, rate_limit_info

    async def get_usage(self, identifier: str) -> dict:
        """Get current rate limit usage for an identifier."""
        key = f"rate_limit:{identifier}"
        current_time = int(time.time())
        window_start = current_time - self.window

        # Clean old entries and count
        await self.redis.zremrangebyscore(key, 0, window_start)
        count = await self.redis.zcard(key)

        return {
            "limit": self.max_requests,
            "used": count,
            "remaining": max(0, self.max_requests - count),
            "reset": current_time + self.window,
        }
