from __future__ import annotations

import re

from fastapi import Body, Depends, FastAPI, File, HTTPException, Path, Query, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.database import create_user, get_user
from app.file_service import delete_file, get_file_path, list_files, save_upload
from app.schemas import (
    CreateUserRequest,
    FilesResponse,
    LoginRequest,
    MessageResponse,
    TokenResponse,
    UploadResponse,
)
from app.web import render_create_user_page, render_homepage, render_user_page

app = FastAPI(title="Multi-User File Upload API")
auth_scheme = HTTPBearer(auto_error=False)
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,64}$")


def validate_username(username: str) -> str:
    if not USERNAME_PATTERN.fullmatch(username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must be 3-64 chars: letters, numbers, underscore, dash.",
        )
    return username


def get_current_user_from_jwt(
    username: str,
    credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
        )

    token_username = decode_access_token(credentials.credentials)
    if token_username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired JWT",
        )

    if token_username != username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own files",
        )

    if get_user(username) is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return username


@app.get("/", response_class=HTMLResponse)
def homepage_route() -> HTMLResponse:
    return HTMLResponse(render_homepage())


@app.get("/create-user", response_class=HTMLResponse)
def create_user_page_route() -> HTMLResponse:
    return HTMLResponse(render_create_user_page())


@app.post("/create-user", response_model=MessageResponse)
def create_user_route(payload: CreateUserRequest) -> MessageResponse:
    username = validate_username(payload.username)

    if get_user(username) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    password_hash = hash_password(payload.password)
    create_user(username=username, password_hash=password_hash)
    return MessageResponse(message="User created")


@app.post("/{username}/login", response_model=TokenResponse)
def login_route(
    username: str = Path(..., min_length=3, max_length=64),
    payload: LoginRequest = Body(...),
) -> TokenResponse:
    username = validate_username(username)

    user = get_user(username)
    if user is None or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(username)
    return TokenResponse(access_token=token)


@app.get("/{username}/files", response_model=FilesResponse)
def list_files_route(
    username: str = Path(..., min_length=3, max_length=64),
    _: str = Depends(get_current_user_from_jwt),
) -> FilesResponse:
    username = validate_username(username)
    return FilesResponse(username=username, files=list_files(username))


@app.post("/{username}/upload", response_model=UploadResponse)
async def upload_file_route(
    username: str = Path(..., min_length=3, max_length=64),
    file: UploadFile = File(...),
    _: str = Depends(get_current_user_from_jwt),
) -> UploadResponse:
    username = validate_username(username)
    try:
        stored_filename = await save_upload(username, file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    return UploadResponse(filename=stored_filename)


@app.delete("/{username}/file/{filename}", response_model=MessageResponse)
def delete_file_route(
    username: str = Path(..., min_length=3, max_length=64),
    filename: str = Path(..., min_length=1),
    _: str = Depends(get_current_user_from_jwt),
) -> MessageResponse:
    username = validate_username(username)

    if not delete_file(username, filename):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    return MessageResponse(message="File deleted")


@app.get("/{username}/file/{filename}")
def file_route(
    username: str = Path(..., min_length=3, max_length=64),
    filename: str = Path(..., min_length=1),
    download: bool = Query(False),
    _: str = Depends(get_current_user_from_jwt),
) -> FileResponse:
    username = validate_username(username)
    file_path = get_file_path(username, filename)

    if file_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    if download:
        return FileResponse(
            path=file_path,
            filename=file_path.name,
            content_disposition_type="attachment",
        )

    return FileResponse(path=file_path, content_disposition_type="inline")


@app.get("/{username}", response_class=HTMLResponse)
def user_dashboard_route(
    username: str = Path(..., min_length=3, max_length=64),
) -> HTMLResponse:
    username = validate_username(username)
    if get_user(username) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return HTMLResponse(render_user_page(username))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
