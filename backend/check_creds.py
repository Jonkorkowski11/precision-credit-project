from sqlmodel import Session, select
from app.database import engine
from app.models.array_enrollment import ArrayEnrollment

def check_enrollments():
    with Session(engine) as session:
        try:
            enrollments = session.exec(select(ArrayEnrollment)).all()
            for e in enrollments:
                print(f"Bureau: {e.bureau_provider} | User: {e.username} | Pass: {e.password}")
            if not enrollments:
                print("No credit monitoring enrollments found in database.")
        except Exception as e:
            print(f"Error reading enrollments: {e}")

if __name__ == "__main__":
    check_enrollments()
