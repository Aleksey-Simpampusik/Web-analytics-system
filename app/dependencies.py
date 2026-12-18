from fastapi import (
    Depends,
    HTTPException,
    Request,
)
from sqlalchemy.orm import (
    Session,
)

from app.data_security import (
    get_user_id_from_token,
)
from app.db import (
    get_db,
)
from app.models.users import User
from app.services.auth_services import (
    SESSION_COOKIE_NAME,
)
from app.roles import (
    ROLE_IDS,
    Role,
)


def get_current_user(
        request: Request,
        db: Session = Depends(get_db),
) -> User:
    token = request.cookies.get(SESSION_COOKIE_NAME)

    if not token:
        raise HTTPException(status_code=401, detail="Пользователь не авторизован.")

    user_id = get_user_id_from_token(token)

    if not user_id:
        raise HTTPException(status_code=401, detail="Сессия не действительна.")

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Пользователь не найден.")

    return user


def require_role(min_role: Role):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if ROLE_IDS[current_user.role] < min_role:
            raise HTTPException(status_code=403, detail="Недостаточно прав")
        return current_user

    return dependency