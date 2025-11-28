from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.assessment import AssessmentSession, QuestionResponse


class SessionService:
    @classmethod
    def start_session(
        cls,
        db: Session,
        email: Optional[str],
        profile_data: Optional[Dict[str, Any]],
    ) -> AssessmentSession:

        user = None
        if email:
            # Try to find existing user
            user = db.query(User).filter(User.email == email).one_or_none()
            if not user:
                user = User(email=email)
                db.add(user)
                db.flush()

        session = AssessmentSession(
            user_id=user.id if user else None,
            status="in_progress",
            profile_data=profile_data or {},
        )

        db.add(session)
        db.commit()
        db.refresh(session)

        return session

    @classmethod
    def _get_session(cls, db: Session, session_id: UUID) -> AssessmentSession:
        session = (
            db.query(AssessmentSession)
            .filter(AssessmentSession.id == session_id)
            .one_or_none()
        )
        if session is None:
            raise ValueError(f"AssessmentSession {session_id} not found")
        return session

    @classmethod
    def submit_response(
        cls,
        db: Session,
        session_id: UUID,
        question_id: str,
        response_type: str,
        value: Optional[float],
        ranks: Optional[Dict[str, int]],
    ) -> QuestionResponse:
        session = cls._get_session(db, session_id)

        if session.status == "completed":
            raise ValueError("Cannot submit responses to a completed session")

        # Map into internal response_json format used by scoring
        if response_type in ("likert", "psychometric"):
            if value is None:
                raise ValueError("Missing 'value' for likert/psychometric response")
            response_json = {"value": value}

        elif response_type == "sjt":
            if not ranks or not isinstance(ranks, dict):
                raise ValueError("Missing or invalid 'ranks' for SJT response")
            response_json = {"ranks": ranks}
        else:
            raise ValueError(f"Unsupported response_type: {response_type}")

        resp = QuestionResponse(
            session_id=session.id,
            question_id=question_id,
            response_type=response_type,
            response_json=response_json,
        )

        db.add(resp)
        db.commit()
        db.refresh(resp)

        return resp

    @classmethod
    def complete_session(cls, db: Session, session_id: UUID) -> AssessmentSession:
        session = cls._get_session(db, session_id)

        if session.status == "completed":
            return session

        session.status = "completed"
        session.completed_at = datetime.utcnow()

        db.commit()
        db.refresh(session)

        return session
