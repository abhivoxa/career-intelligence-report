from backend.core.database.session import SessionLocal
from backend.models.assessment import AssessmentSession, QuestionResponse, SessionScore
from backend.models.user import User
from backend.models.report_snapshot import ReportSnapshot

def main():
    db = SessionLocal()
    try:
        # Delete in FK-safe order
        deleted_snapshots = db.query(ReportSnapshot).delete()
        deleted_scores = db.query(SessionScore).delete()
        deleted_responses = db.query(QuestionResponse).delete()
        deleted_sessions = db.query(AssessmentSession).delete()
        deleted_users = db.query(User).delete()

        db.commit()

        print("=== Test data cleared ===")
        print(f"SessionScore rows deleted: {deleted_scores}")
        print(f"QuestionResponse rows deleted: {deleted_responses}")
        print(f"AssessmentSession rows deleted: {deleted_sessions}")
        print(f"User rows deleted: {deleted_users}")

    finally:
        db.close()
        print("DB session closed.")


if __name__ == "__main__":
    main()
