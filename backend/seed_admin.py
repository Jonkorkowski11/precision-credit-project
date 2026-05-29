from sqlmodel import Session, select
from app.database import engine
from app.models.user import User
from app.security.auth import hash_password

def create_admin():
    email = "admin@percision.com"
    password = "Admin123!"
    
    with Session(engine) as session:
        # Check if user already exists
        existing = session.exec(select(User).where(User.email == email)).first()
        if existing:
            print(f"User {email} already exists.")
            return

        # Create new admin user
        admin = User(
            email=email,
            hashed_password=hash_password(password),
            first_name="Admin",
            last_name="User",
            role="ADMIN",
            is_active=True
        )
        session.add(admin)
        session.commit()
        print(f"Successfully created admin user: {email}")
        print(f"Password: {password}")

if __name__ == "__main__":
    create_admin()
