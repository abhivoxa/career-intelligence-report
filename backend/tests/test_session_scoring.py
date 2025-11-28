from backend.core.database.session import SessionLocal
from backend.models.user import User
from backend.models.assessment import AssessmentSession, QuestionResponse
from backend.services.scoring.session_scoring_service import SessionScoringService


def main():
    db = SessionLocal()
    try:
        # 1) Create a test user
        user = User(email="test_scoring@example.com")
        db.add(user)
        db.flush()  # get user.id without commit

        # 2) Create an assessment session
        session = AssessmentSession(
            user_id=user.id,
            status="completed",
            profile_data={"test_case": "session_scoring_example"},
        )
        db.add(session)
        db.flush()  # get session.id

        # 3) Add responses matching our earlier pure-engine test:

        # Q1: non-reverse likert, value = 4
        resp_q1 = QuestionResponse(
            session_id=session.id,
            question_id="Q1",
            response_type="likert",
            response_json={"value": 4},
        )

        # Q2: reverse-coded psychometric, value = 2
        resp_q2 = QuestionResponse(
            session_id=session.id,
            question_id="Q2",
            response_type="psychometric",
            response_json={"value": 2},
        )

        # SJT1: SJT scenario, user ranks A=1, B=2, C=3, D=4
        resp_sjt1 = QuestionResponse(
            session_id=session.id,
            question_id="SJT1",
            response_type="sjt",
            response_json={
                "ranks": {
                    "A": 1,
                    "B": 2,
                    "C": 3,
                    "D": 4,
                }
            },
        )

        db.add_all([resp_q1, resp_q2, resp_sjt1])
        db.commit()
        db.refresh(session)

        print(f"Created session_id: {session.id}")

        # 4) Score the session using the DB-aware service
        scores = SessionScoringService.score_session(db, session.id)

        print("=== DB-backed Likert/Psychometric Scores ===")
        print(scores["likert_psychometric"])

        print("=== DB-backed SJT Scores ===")
        print(scores["sjt"])

    finally:
        db.close()
        print("DB session closed.")


if __name__ == "__main__":
    main()
