from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from config.settings import settings
from dependencies.dependencies import CurrentUser, get_auth_service
from schemas.user import MessageResponse, UserCreate, UserResponse
from services.auth import AuthService

router = APIRouter()

_COOKIE_NAME = "access_token"
_COOKIE_MAX_AGE = settings.access_token_expire_minutes * 60  # seconds


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=False,          # set True in production (HTTPS)
        samesite="lax",
        max_age=_COOKIE_MAX_AGE,
        path="/",
    )


@router.post("/login", response_model=UserResponse, status_code=status.HTTP_200_OK)
def login(
    response: Response,
    data: Annotated[OAuth2PasswordRequestForm, Depends()],
    userService: Annotated[AuthService, Depends(get_auth_service)],
):
    user, token = userService.authenticate_user(data.username, data.password)
    _set_auth_cookie(response, token)
    return user


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(
    response: Response,
    data: UserCreate,
    userService: Annotated[AuthService, Depends(get_auth_service)],
):
    user, token = userService.register_user(data)
    _set_auth_cookie(response, token)
    return user


@router.post("/logout", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def logout(response: Response):
    response.delete_cookie(key=_COOKIE_NAME, path="/")
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_current_user_controller(current_user: CurrentUser):
    return current_user
