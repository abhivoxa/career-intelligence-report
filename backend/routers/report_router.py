from datetime import date, timedelta, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.core.database.session import SessionLocal
from backend.services.report.generator import ReportGenerator
from backend.services.narrative.service import NarrativeService

# NEW IMPORTS
from backend.models.assessment import AssessmentSession
from backend.models.report_snapshot import ReportSnapshot


router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -------------------------------------------
# NEW: helper – get Monday of current week
# -------------------------------------------
def current_week_start() -> date:
    today = date.today()
    # Monday = 0
    return today - timedelta(days=today.weekday())


# -------------------------------------------
# NEW: weekly max LLM calls per email
# -------------------------------------------
MAX_ATTEMPTS_PER_WEEK = 3


# -------------------------------------------
# Existing structural report (no narrative)
# -------------------------------------------
@router.get("/sessions/{session_id}/report")
def get_report(session_id: UUID, db=Depends(get_db)):
    """
    Returns the full Career Intelligence Report JSON for a given session.
    - Ensures scores exist (computes and persists them if missing)
    - Then builds a structured report object.
    """
    try:
        report = ReportGenerator.build_report(db, session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return report


# -------------------------------------------
# UPDATED: Full Report (narratives + LLM caching)
# -------------------------------------------
@router.get("/sessions/{session_id}/report/full")
def get_full_report(session_id: UUID, db=Depends(get_db)):
    """
    Returns the full Career Intelligence Report with narrative sections populated.
    - Uses the structural report from ReportGenerator as the single source of truth.
    - Reuses cached narratives if a snapshot exists, otherwise calls the LLM and stores.    
    """

    # 1. Load assessment session
    session = (
        db.query(AssessmentSession)
        .options(joinedload(AssessmentSession.user))
        .filter(AssessmentSession.id == session_id)
        .one_or_none()
    )

    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Identify user email (from user or inline profile)
    user = session.user
    email = (user.email if user and user.email else None) or (
        (session.profile_data or {}).get("email")
    )

    week_start = current_week_start()

    # 2. Check snapshot cache for this user this week
    snapshot = (
        db.query(ReportSnapshot)
        .filter(
            ReportSnapshot.session_id == session_id
            
        )
        .order_by(ReportSnapshot.created_at.desc())
        .first()
    )

    # If they hit the weekly limit: return last cached version
    if snapshot and snapshot.attempts >= MAX_ATTEMPTS_PER_WEEK:
        return snapshot.report_json

    # 3. Build fresh base report + narrative
    try:
        base_report = ReportGenerator.build_report(db, session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    enriched = NarrativeService.enrich_report(base_report)

    now = datetime.utcnow()
    week_start = current_week_start()

    # 4. Store or update snapshot
    if snapshot:
        snapshot.report_json = enriched
        snapshot.attempts += 1
        snapshot.updated_at = now
        snapshot.week_start = week_start
        snapshot.user_email = email

    else:
        snapshot = ReportSnapshot(
            session_id=session_id,
            user_id=session.user_id,
            user_email=email,
            week_start=week_start,
            attempts=1,
            report_json=enriched,
            created_at=now,
            updated_at=now,
        )
        db.add(snapshot)

    db.commit()
    return enriched
