from backend.core.database.session import SessionLocal
from backend.models.user import User
from backend.models.assessment import AssessmentSession, QuestionResponse, SessionScore
from backend.services.scoring.session_scoring_service import SessionScoringService


def main():
    db = SessionLocal()
    try:
        # 1. Create user + session
        user = User(email="persist_test@example.com")
        db.add(user)
        db.flush()

        session = AssessmentSession(
            user_id=user.id,
            status="completed"
        )
        db.add(session)
        db.flush()

        # 2. Insert responses (same toy values)
        db.add_all([
            QuestionResponse(
                session_id=session.id,
                question_id="Q1",
                response_type="likert",
                response_json={"value": 4},
            ),
            QuestionResponse(
                session_id=session.id,
                question_id="Q2",
                response_type="psychometric",
                response_json={"value": 2},
            ),
            QuestionResponse(
                session_id=session.id,
                question_id="SJT1",
                response_type="sjt",
                response_json={"ranks": {"A": 1, "B": 2, "C": 3, "D": 4}},
            )
        ])
        db.commit()

        print(f"Session created: {session.id}")

        # 3. Run & save scores
        SessionScoringService.save_scores_for_session(db, session.id)

        # 4. Query stored scores
        rows = (
            db.query(SessionScore)
            .filter(SessionScore.session_id == session.id)
            .all()
        )

        print("\nPersisted rows in session_scores table:")
        for r in rows:
            print(r.score_type, r.key, r.value)

        print(f"\nCount stored: {len(rows)}")

    finally:
        db.close()
        print("\nDB session closed.")


if __name__ == "__main__":
    main()
