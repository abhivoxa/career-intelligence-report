from backend.core.database.session import SessionLocal
from backend.models.user import User
from backend.models.assessment import AssessmentSession, QuestionResponse
from backend.services.scoring.session_scoring_service import SessionScoringService
from backend.services.report.generator import ReportGenerator


def main():
    db = SessionLocal()
    try:
        # 1. Create user + session
        user = User(email="report_test@example.com")
        db.add(user)
        db.flush()

        session = AssessmentSession(
            user_id=user.id,
            status="completed",
            profile_data={
                "role_title": "Senior Product Manager",
                "years_experience": 8,
                "market_position": {
                    "company_tier": "scaleup",
                    "education_tier": "tier1_mba",
                    "geo": "global",
                },
            },
        )
        db.add(session)
        db.flush()

        # 2. Insert toy responses (same as scoring tests)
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
            ),
        ])
        db.commit()

        print(f"Created session_id: {session.id}")

        # 3. Ensure scores exist
        SessionScoringService.save_scores_for_session(db, session.id)

        # 4. Build report
        report = ReportGenerator.build_report(db, session.id)

        print("\n=== Report Top-Level Keys ===")
        print(list(report.keys()))

        print("\n=== Metadata ===")
        print(report["metadata"])

        print("\n=== Profile ===")
        print(report["profile"])

        print("\n=== Domains Section ===")
        print(report["domains"])

        print("\n=== SJT Section ===")
        print(report["sjt"])

        print("\n=== Market Position Section ===")
        print(report["market_position"])

    finally:
        db.close()
        print("\nDB session closed.")


if __name__ == "__main__":
    main()
