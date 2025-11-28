from __future__ import annotations

from datetime import datetime, date
from typing import Any
from uuid import UUID

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID


from backend.core.database.base import Base


class ReportSnapshot(Base):
    """
    Caches the full enriched report (with narratives) so we don't
    re-run LLMs every time the user refreshes or opens print view.

    We also track weekly attempts per user email to avoid overuse.
    """

    __tablename__ = "report_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("assessment_sessions.id"),
        index=True,
        nullable=False,
    )

    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id"),
        index=True,
        nullable=True,
    )

    user_email: Mapped[str | None] = mapped_column(
        String(255),
        index=True,
        nullable=True,
    )

    week_start: Mapped[date] = mapped_column(Date, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=1)

    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    session = relationship("AssessmentSession", backref="report_snapshots")
