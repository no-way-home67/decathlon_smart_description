from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.core.dependencies import get_store
from app.models.auth import AuthResponse, LoginRequest, RegisterRequest
from app.models.user import UserProfile
from app.repositories.json_store import JsonFileStore
from app.services.auth import AuthenticationError, login, logout, register, user_for_token

router = APIRouter()


def bearer_token(authorization: Annotated[str | None, Header()] = None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    return token.strip() if scheme.lower() == "bearer" and token.strip() else None


def _unauthorized(error: AuthenticationError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=str(error),
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def post_register(payload: RegisterRequest, store: JsonFileStore = Depends(get_store)) -> AuthResponse:
    return register(store, payload)


@router.post("/login", response_model=AuthResponse)
def post_login(payload: LoginRequest, store: JsonFileStore = Depends(get_store)) -> AuthResponse:
    try:
        return login(store, payload)
    except AuthenticationError as error:
        raise _unauthorized(error) from error


@router.get("/me", response_model=UserProfile)
def read_me(token: str | None = Depends(bearer_token), store: JsonFileStore = Depends(get_store)) -> UserProfile:
    try:
        return user_for_token(store, token)
    except AuthenticationError as error:
        raise _unauthorized(error) from error


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def post_logout(token: str | None = Depends(bearer_token), store: JsonFileStore = Depends(get_store)) -> Response:
    logout(store, token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
