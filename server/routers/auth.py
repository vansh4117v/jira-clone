from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from config.db import get_db
from dependencies.dependencies import CurrentUser, get_auth_service
from schemas.user import AuthResponse, UserCreate, UserResponse, Token
from services.auth import AuthService

router = APIRouter()


@router.post("/login", response_model=Token, status_code=status.HTTP_200_OK)
def login(
    # data: LoginRequest,
    data: Annotated[OAuth2PasswordRequestForm, Depends()],
    userService: Annotated[AuthService, Depends(get_auth_service)],
):
    result = userService.authenticate_user(data.username, data.password)
    return result


@router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
def register(
    data: UserCreate,
    userService: Annotated[AuthService, Depends(get_auth_service)],
):
    result = userService.register_user(data)
    return result


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_current_user_controller(current_user: CurrentUser):
    return current_user
