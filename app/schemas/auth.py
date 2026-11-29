from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """
    Datos que el usuario envía para iniciar sesión.
    """

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    """
    Datos del registro público. Siempre crea un usuario con rol Cliente:
    el visitante no puede elegir su rol.
    """

    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    address: str | None = Field(default=None, max_length=255)


class TokenResponse(BaseModel):
    """
    Respuesta que entrega el backend cuando
    la autenticación es exitosa.
    """

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
