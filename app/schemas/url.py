from datetime import datetime
from typing import Optional, Dict, List
from pydantic import BaseModel, HttpUrl, Field


class URLCreate(BaseModel):
    """Schema for creating a new shortened URL."""
    url: HttpUrl = Field(..., description="The original URL to shorten")
    custom_alias: Optional[str] = Field(None, min_length=3, max_length=20, description="Custom short code")
    expires_in_days: Optional[int] = Field(None, ge=1, le=365, description="Expiration in days")


class URLResponse(BaseModel):
    """Schema for URL response."""
    short_url: str
    short_code: str
    original_url: str
    created_at: datetime
    expires_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClickData(BaseModel):
    """Schema for click data."""
    date: str
    clicks: int


class URLStats(BaseModel):
    """Schema for URL statistics."""
    short_code: str
    original_url: str
    total_clicks: int
    unique_visitors: int
    created_at: datetime
    analytics: Dict[str, Dict[str, int]]
    clicks_over_time: List[ClickData]

    class Config:
        from_attributes = True
