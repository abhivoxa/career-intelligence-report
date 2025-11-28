import uuid
from datetime import datetime
from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    Text,
    JSON,
    Float,
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped,mapped_column,relationship

from backend.core.database.base import Base


class AssessmentSession(Base):
    """
    One run of the Career Intelligence assessment for a given user.
    """
    __tablename__ = "assessment_sessions"

    id:Mapped[uuid.UUID|None]=mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id:Mapped[uuid.UUID|None]=mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )

    status:Mapped[str]=mapped_column(
        String(32),
        default="in_progress", #in_progress | completed | aborted
        nullable=False,
    )

     # Optional: store raw profile info (role, years exp, sector) as JSON
    profile_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    user = relationship("User", backref="assessment_sessions")
    responses = relationship("QuestionResponse", back_populates="session")
    scores = relationship("SessionScore", back_populates="session")
    report = relationship("Report", back_populates="session", uselist=False)

    # Relationships
    user = relationship("User", backref="assessment_sessions")
    responses = relationship("QuestionResponse", back_populates="session")
    scores = relationship("SessionScore", back_populates="session")



class QuestionResponse(Base):
    """
    Stores a single response to a questionnaire item or SJT scenario.
    Flexible JSON payload so blueprint changes don't require DB migrations.
    """
    __tablename__ = "question_responses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assessment_sessions.id"),
        nullable=False,
    )
    question_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    # e.g. "likert", "sjt_rank", "profile", etc.
    response_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    # Raw structured response; scoring engine will interpret it
    response_json: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    session = relationship("AssessmentSession", back_populates="responses")


class SessionScore(Base):
    """
    Stores computed scores for a session:
    - domain, subdomain
    - psych traits
    - SJT dimensions
    - market position metrics
    """
    __tablename__ = "session_scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assessment_sessions.id"),
        nullable=False,
    )
    # e.g. "domain", "subdomain", "trait", "sjt", "market_position", "overall"
    score_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    # e.g. "strategic_thinking", "influence", "risk_orientation", "tier_score"
    key: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    value: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    # Optional: extra info, like normalized scores, percentiles, raw sums
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    session = relationship("AssessmentSession", back_populates="scores")


class Report(Base):
    """
    Stores the full generated report (narrative + scores) as JSON for a session.
    """
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assessment_sessions.id"),
        nullable=False,
        unique=True,
    )
    # Full report JSON matching the blueprint report template
    report_json: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    # Optional: a short summary string (for quick list views later)
    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    session = relationship("AssessmentSession", back_populates="report")