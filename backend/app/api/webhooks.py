import hashlib
import hmac

import structlog
from fastapi import APIRouter, Header, HTTPException, Request
from redis import Redis
from rq import Queue

from app.config import settings
from app.services.database import session_factory
from app.services.db_models import Review

log = structlog.get_logger()
router = APIRouter()

_redis = Redis.from_url(settings.redis_url)
_queue = Queue("prism-reviews", connection=_redis)


def _verify_github_signature(payload: bytes, sig_header: str) -> bool:
    """HMAC-SHA256 signature check — rejects forged webhooks."""
    if not sig_header.startswith("sha256="):
        return False
    expected = hmac.new(
        settings.github_webhook_secret.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    received = sig_header.removeprefix("sha256=")
    # compare_digest is constant-time — prevents timing attacks
    return hmac.compare_digest(expected, received)


@router.post("/github")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(...),
    x_hub_signature_256: str = Header(...),
):
    body = await request.body()

    if not _verify_github_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if x_github_event != "pull_request":
        return {"status": "ignored", "event": x_github_event}

    payload = await request.json()
    action = payload.get("action")

    # Only review on these actions — not on label/milestone changes
    if action not in ("opened", "synchronize", "reopened"):
        return {"status": "ignored", "action": action}

    pr = payload["pull_request"]
    repo = payload["repository"]["full_name"]
    pr_number = pr["number"]
    commit_sha = pr["head"]["sha"]
    pr_id = pr["id"]

    # Idempotency: skip if we've already queued this exact commit
    dedup_key = f"prism:dedup:{repo}:{pr_number}:{commit_sha}"
    if _redis.exists(dedup_key):
        log.info("duplicate webhook ignored", repo=repo, pr_number=pr_number)
        return {"status": "duplicate"}

    # Set dedup key with 1-hour TTL
    _redis.setex(dedup_key, 3600, "1")

    # Create a pending review record in Postgres
    async with session_factory() as session:
        review = Review(
            pr_id=pr_id,
            repo=repo,
            pr_number=pr_number,
            commit_sha=commit_sha,
            status="pending",
        )
        session.add(review)
        await session.commit()
        await session.refresh(review)
        review_db_id = review.id

    # Enqueue the LangGraph job — the worker picks this up asynchronously
    _queue.enqueue(
        "app.agents.runner.run_review",
        kwargs={
            "review_db_id": review_db_id,
            "repo": repo,
            "pr_number": pr_number,
            "commit_sha": commit_sha,
        },
        job_timeout=300,  # 5 minutes max per review
    )

    log.info("review queued", repo=repo, pr_number=pr_number, review_id=review_db_id)
    return {"status": "queued", "review_id": review_db_id}
