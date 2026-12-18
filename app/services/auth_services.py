from fastapi import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_security import (
    SESSION_MAX_AGE,
    create_session_token,
    verify_password,
)
from app.models.users import User

SESSION_COOKIE_NAME = "session"


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.username == username))

    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None

    return user


def set_session_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        SESSION_COOKIE_NAME,
        create_session_token(user_id),
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE_NAME)