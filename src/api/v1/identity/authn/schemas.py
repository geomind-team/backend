from pydantic import BaseModel, Field

from src.core.security.schemas import UserResponse


class Credentials(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=128)


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str


class TokenResponse(TokenPairResponse):
    user: UserResponse


class RefreshRequest(BaseModel):
    refresh_token: str


class SignUp(BaseModel):
    """A new account: every new user is a member and brings their own model key."""

    name: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
