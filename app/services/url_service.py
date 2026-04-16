import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from user_agents import parse

from app.models.url import URL, Click
from app.config import get_settings

settings = get_settings()


class URLService:
    """Service for URL shortening operations."""

    def __init__(self, redis_client):
        self.redis = redis_client
        self.cache_ttl = 3600  # 1 hour

    @staticmethod
    def generate_short_code(length: int = 6) -> str:
        """Generate a random short code."""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    async def get_url(self, short_code: str) -> Optional[str]:
        """Get original URL from cache or database."""
        # Try cache first
        cached = await self.redis.get(f"url:{short_code}")
        if cached:
            return cached
        return None

    async def create_url(
        self,
        db: AsyncSession,
        original_url: str,
        custom_alias: Optional[str] = None,
        user_id: Optional[int] = None,
        expires_in_days: Optional[int] = None,
    ) -> URL:
        """Create a new shortened URL."""
        short_code = custom_alias or self.generate_short_code(settings.short_code_length)

        # Check if custom alias is taken
        if custom_alias:
            existing = await db.execute(select(URL).where(URL.short_code == custom_alias))
            if existing.scalar_one_or_none():
                raise ValueError("Custom alias already taken")

        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)

        url = URL(
            short_code=short_code,
            original_url=str(original_url),
            user_id=user_id,
            expires_at=expires_at,
        )

        db.add(url)
        await db.commit()
        await db.refresh(url)

        # Cache the URL
        await self.redis.setex(f"url:{short_code}", self.cache_ttl, str(original_url))

        return url

    async def track_click(
        self,
        short_code: str,
        user_agent: str,
        ip_address: str,
        referrer: str,
    ) -> None:
        """Track a click event (fire and forget)."""
        # Parse user agent
        ua = parse(user_agent)

        click_data = {
            "short_code": short_code,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "referrer": referrer,
            "device_type": "Mobile" if ua.is_mobile else "Tablet" if ua.is_tablet else "Desktop",
            "browser": ua.browser.family,
            "os": ua.os.family,
            "clicked_at": datetime.utcnow().isoformat(),
        }

        # Store in Redis for async processing
        await self.redis.lpush("clicks_queue", str(click_data))

    async def get_stats(self, db: AsyncSession, short_code: str) -> Optional[Dict[str, Any]]:
        """Get URL statistics."""
        result = await db.execute(select(URL).where(URL.short_code == short_code))
        url = result.scalar_one_or_none()

        if not url:
            return None

        # Get click statistics
        clicks_result = await db.execute(
            select(Click).where(Click.url_id == url.id)
        )
        clicks = clicks_result.scalars().all()

        # Aggregate analytics
        browsers: Dict[str, int] = {}
        devices: Dict[str, int] = {}
        countries: Dict[str, int] = {}
        unique_ips = set()

        for click in clicks:
            if click.browser:
                browsers[click.browser] = browsers.get(click.browser, 0) + 1
            if click.device_type:
                devices[click.device_type] = devices.get(click.device_type, 0) + 1
            if click.country:
                countries[click.country] = countries.get(click.country, 0) + 1
            if click.ip_address:
                unique_ips.add(click.ip_address)

        return {
            "short_code": short_code,
            "original_url": url.original_url,
            "total_clicks": len(clicks),
            "unique_visitors": len(unique_ips),
            "created_at": url.created_at,
            "analytics": {
                "browsers": browsers,
                "devices": devices,
                "countries": countries,
            },
            "clicks_over_time": [],  # Implement time-series aggregation
        }
