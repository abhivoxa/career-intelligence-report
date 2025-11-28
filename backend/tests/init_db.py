from backend.core.database.session import engine
from backend.core.database.base import Base

#import models so that they are registered with base.metadata

from backend.models.user import User #noqa:F401
from backend.models.assessment import (
    AssessmentSession,
    QuestionResponse,
    SessionScore,
    Report,
)

def main():
    print("Creating tables in Supabase Postgres...")
    Base.metadata.create_all(bind=engine)
    print("Done.")


if __name__=="__main__":
    main()