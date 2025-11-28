from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException

from backend.core.database.session import SessionLocal
from backend.schemas.session import StartSessionRequest, StartSessionResponse,SubmitResponseRequest,SubmitResponseResponse,CompleteSessionResponse
from backend.services.session.service import SessionService

from backend.services.scoring.session_scoring_service import SessionScoringService
from backend.services.report.generator import ReportGenerator

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/sessions/start", response_model=StartSessionResponse)
def start_session(payload: StartSessionRequest, db=Depends(get_db)):
    """
    Start a new assessment session.
    - payload.profile is now a structured SessionProfileInput object.
    - We convert it into plain dict and pass to SessionService.
    """

    # NEW: Convert structured profile into dict
    profile_dict = payload.profile.model_dump(exclude_none=True)

    session = SessionService.start_session(
        db=db,
        email=payload.email,
        profile_data=profile_dict,  # send structured profile into DB
    )

    return StartSessionResponse(session_id=str(session.id))

@router.post(
    "/sessions/{session_id}/response",
    response_model=SubmitResponseResponse,
)
def submit_response(
    session_id: UUID,
    payload: SubmitResponseRequest,
    db=Depends(get_db),
):
    try:
        SessionService.submit_response(
            db=db,
            session_id=session_id,
            question_id=payload.question_id,
            response_type=payload.response_type,
            value=payload.value,
            ranks=payload.ranks,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return SubmitResponseResponse(
        session_id=str(session_id),
        question_id=payload.question_id,
    )


@router.post(
    "/sessions/{session_id}/complete",
    response_model=CompleteSessionResponse,
)
def complete_session(session_id: UUID, db=Depends(get_db)):
    try:
        session = SessionService.complete_session(db, session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Compute and persist scores
    SessionScoringService.save_scores_for_session(db, session.id)

    # Build base report JSON (no narrative)
    report = ReportGenerator.build_report(db, session.id)

    return CompleteSessionResponse(
        session_id=str(session.id),
        status=session.status,
        report=report,
    )
