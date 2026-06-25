from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.database import get_session
from app.services.db_models import Review

router = APIRouter()


@router.get("/")
async def list_reviews(
    limit: int = 20,
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Review).order_by(Review.created_at.desc()).limit(limit).offset(offset)
    )
    reviews = result.scalars().all()
    return [
        {
            "id": r.id,
            "repo": r.repo,
            "pr_number": r.pr_number,
            "overall_verdict": r.overall_verdict,
            "critical_count": r.critical_count,
            "warning_count": r.warning_count,
            "info_count": r.info_count,
            "status": r.status,
            "created_at": r.created_at,
            "completed_at": r.completed_at,
        }
        for r in reviews
    ]


@router.get("/{review_id}")
async def get_review(
    review_id: int,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Review).where(Review.id == review_id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return {
        "id": review.id,
        "repo": review.repo,
        "pr_number": review.pr_number,
        "commit_sha": review.commit_sha,
        "overall_verdict": review.overall_verdict,
        "critical_count": review.critical_count,
        "warning_count": review.warning_count,
        "info_count": review.info_count,
        "review_data": review.review_data,
        "status": review.status,
        "error_message": review.error_message,
        "created_at": review.created_at,
        "completed_at": review.completed_at,
    }
