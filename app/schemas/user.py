from pydantic import BaseModel, Field, model_validator


class RegisterSchema(BaseModel):
    username: str = Field(min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=6, max_length=100)
    confirm_password: str = Field(min_length=6, max_length=100)

    @model_validator(mode="after")
    def passwords_match(self) -> "RegisterSchema":
        if self.password != self.confirm_password:
            raise ValueError("Пароли не совпадают")
        return self
