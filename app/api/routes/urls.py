from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.url import URL
from app.models.user import User
from app.schemas.url import URLCreate, URLResponse, URLStats
from app.services.url_service import URLService
from app.api.deps import get_current_user, check_rate_limit
from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post(
    "/shorten",
    response_model=URLResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_rate_limit)],
)
async def create_short_url(
    url_data: URLCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Create a new shortened URL."""
    url_service = URLService(request.app.state.redis)

    try:
        url = await url_service.create_url(
            db=db,
            original_url=str(url_data.url),
            custom_alias=url_data.custom_alias,
            user_id=current_user.id if current_user else None,
            expires_in_days=url_data.expires_in_days,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return URLResponse(
        short_url=f"{settings.base_url}/{url.short_code}",
        short_code=url.short_code,
        original_url=url.original_url,
        created_at=url.created_at,
        expires_at=url.expires_at,
    )


@router.get("/urls/{short_code}/stats", response_model=URLStats)
async def get_url_stats(
    short_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get statistics for a shortened URL."""
    url_service = URLService(request.app.state.redis)
    stats = await url_service.get_stats(db, short_code)

    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="URL not found",
        )

    return URLStats(**stats)


@router.delete("/urls/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_url(
    short_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a shortened URL."""
    result = await db.execute(
        select(URL).where(URL.short_code == short_code, URL.user_id == current_user.id)
    )
    url = result.scalar_one_or_none()

    if not url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="URL not found or you don't have permission",
        )

    # Remove from cache
    await request.app.state.redis.delete(f"url:{short_code}")

    # Delete from database
    await db.delete(url)
    await db.commit()


@router.get("/urls", response_model=list[URLResponse])
async def list_user_urls(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = 20,
):
    """List all URLs created by the current user."""
    result = await db.execute(
        select(URL)
        .where(URL.user_id == current_user.id)
        .order_by(URL.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    urls = result.scalars().all()

    return [
        URLResponse(
            short_url=f"{settings.base_url}/{url.short_code}",
            short_code=url.short_code,
            original_url=url.original_url,
            created_at=url.created_at,
            expires_at=url.expires_at,
        )
        for url in urls
    ]
