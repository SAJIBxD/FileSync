from __future__ import annotations

from pydantic import BaseModel, Field


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=3, max_length=256)


class LoginRequest(BaseModel):
    password: str = Field(min_length=3, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class FilesResponse(BaseModel):
    username: str
    files: list[str]


class MessageResponse(BaseModel):
    message: str


class UploadResponse(BaseModel):
    filename: str
