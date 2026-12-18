from sqlalchemy import (
    select,
)

from app.db import (
    SessionLocal,
)
from app.models.users import (
    User,
)
from app.data_security import (
    hash_password,
)

BASE_USERS = {
    "analyst": ["1234", "analyst"],
    "manager": ["1234", "manager"],
    "admin": ["1234", "admin"],
    "superuser": ["1234", "superuser"],
}


def main():
    with SessionLocal() as session:
        for username, values in BASE_USERS.items():
            password = values[0]
            role = values[1]

            existing = session.scalar(select(User).where(User.username == username))

            if existing:
                print(f"Пользователь {username} уже существует в системе.")

                continue

            user = User(
                username=username,
                password_hash=hash_password(password),
                role=role,
                is_active=True,
            )

            session.add(user)

        session.commit()


if __name__ == "__main__":
    main()