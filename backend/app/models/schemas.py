from typing import Annotated, Literal
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class FileChange(BaseModel):
    filename: str
    status: Literal["added", "modified", "removed", "renamed"]
    patch: str  # raw unified diff for this file
    additions: int
    deletions: int


class Finding(BaseModel):
    file: str
    line_start: int
    line_end: int
    severity: Literal["critical", "warning", "info"]
    category: str  # e.g. "SQL Injection", "N+1 Query", "Missing Test"
    description: str
    suggestion: str
    confidence: Annotated[float, Field(ge=0.0, le=1.0)]


class SynthesizedReview(BaseModel):
    summary: str  # 2-3 sentence TL;DR
    critical_count: int
    warning_count: int
    info_count: int
    findings: list[Finding]  # merged, deduplicated, prioritized
    overall_verdict: Literal["approve", "request_changes", "comment"]
    confidence: Annotated[float, Field(ge=0.0, le=1.0)]


# ── LangGraph State ──────────────────────────────────────────────────────────
# TypedDict (not Pydantic BaseModel) because LangGraph requires TypedDict for state.
# Every node reads from and writes to this single object.

class PRReviewState(TypedDict):
    # Input
    pr_id: int
    repo: str          # "owner/repo"
    pr_number: int
    diff: str          # raw unified diff from GitHub API
    files_changed: list[FileChange]

    # Specialist agent outputs (populated in parallel via Send API)
    security_findings: list[Finding]
    performance_findings: list[Finding]
    coverage_findings: list[Finding]
    style_findings: list[Finding]

    # Synthesis
    synthesized_review: SynthesizedReview | None
    critique_feedback: str  # feedback from Critique Agent on retry
    retry_count: int

    # Final
    final_comment: str
    posted: bool
