from backend.core.database.session import SessionLocal
from backend.models.user import User

def main():
    print("Opening DB Session...")
    db=SessionLocal()
    try:
        #just count users, should be 0 for fresh DB
        count=db.query(User).count()
        print("User Count:",count)
    finally:
        db.close()
        print("Session Closed.")


if __name__=="__main__":
    main()
    