import os

from itsdangerous import (
    BadSignature,
    SignatureExpired,
    URLSafeTimedSerializer,
)
from pwdlib import PasswordHash


SECRET_KEY = os.getenv("SECRET_KEY", "you-will-never-guess_haha")
SESSION_MAX_AGE = 60*60*24*7

_password_hasher = PasswordHash.recommended()
_serializer = URLSafeTimedSerializer(SECRET_KEY)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hasher.verify(password, password_hash)


def create_session_token(user_id: int) -> str:
    return _serializer.dumps({"user_id": user_id})


def get_user_id_from_token(token: str) -> int | None:
    try:
        return _serializer.loads(token, max_age=SESSION_MAX_AGE)["user_id"]
    except (BadSignature, SignatureExpired, KeyError, TypeError, ValueError):
        return None

