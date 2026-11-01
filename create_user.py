"""
Laboratory Activity 27 - Develop User Login

Creates a login account, or resets the password of an existing one.
Run it from the project folder (the one with app.py):

    python create_user.py

It asks for a username, a password and a role. Passwords are saved as a
secure hash, never as plain text.
"""
import getpass
from werkzeug.security import generate_password_hash

from app import create_app
from models.database import db
from models.models import User, UserRole
from controllers.auth_controller import password_problems

DEFAULT_ROLES = [
    ("Administrator", "Full system"),
    ("Manager", "Reports, staff, services"),
    ("Receptionist", "Customers, appointments"),
    ("Staff", "Assigned appointments/services"),
    ("Cashier", "Billing and payments"),
]


def main():
    app = create_app()
    with app.app_context():
        # make sure the 5 suggested roles exist
        for name, desc in DEFAULT_ROLES:
            if not UserRole.query.filter(db.func.lower(UserRole.role_name) == name.lower()).first():
                db.session.add(UserRole(role_name=name, description=desc))
        db.session.commit()

        username = input("Username: ").strip()
        if not username:
            print("Username is required.")
            return

        while True:
            password = getpass.getpass("Password (typing is hidden): ")
            problems = password_problems(password, username)
            if problems:
                print("\n".join("  - " + p for p in problems))
                continue
            if getpass.getpass("Confirm password: ") != password:
                print("  - Passwords do not match.")
                continue
            break

        roles = UserRole.query.order_by(UserRole.role_id).all()
        print("\nRoles:")
        for i, r in enumerate(roles, start=1):
            print(f"  {i}. {r.role_name}")
        choice = input("Choose a role number [1]: ").strip() or "1"
        role = roles[int(choice) - 1] if choice.isdigit() and 1 <= int(choice) <= len(roles) else roles[0]

        user = User.query.filter(db.func.lower(User.username) == username.lower()).first()
        if user:
            user.password_hash = generate_password_hash(password)
            user.role_id = role.role_id
            user.status = "active"
            action = "updated"
        else:
            db.session.add(User(
                username=username,
                password_hash=generate_password_hash(password),
                role_id=role.role_id,
                status="active",
            ))
            action = "created"
        db.session.commit()
        print(f"\nAccount '{username}' {action} as {role.role_name}. You can log in now.")


if __name__ == "__main__":
    main()
