from sqlmodel import Session, select
from app.database import engine
from app.models.user import User

def check_users():
    with Session(engine) as session:
        try:
            users = session.exec(select(User)).all()
            for u in users:
                print(f"User: {u.email} | Role: {u.role}")
            if not users:
                print("No users found in database.")
        except Exception as e:
            print(f"Error reading users: {e}")

if __name__ == "__main__":
    check_users()
