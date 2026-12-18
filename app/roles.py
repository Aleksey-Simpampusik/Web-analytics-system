from enum import IntEnum


class Role(IntEnum):
    ANALYST = 1
    MANAGER = 2
    ADMIN = 3
    SUPERUSER = 4


ROLE_IDS: dict[str, Role] = {
    "analyst": Role.ANALYST,
    "manager": Role.MANAGER,
    "admin": Role.ADMIN,
    "superuser": Role.SUPERUSER,
}
