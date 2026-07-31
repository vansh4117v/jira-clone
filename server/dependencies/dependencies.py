from typing import Annotated

from fastapi import Depends, HTTPException
from config.db import get_db
from models.user import User
from server.services.projects import ProjectService
from services.auth import AuthService
from services.token import TokenService
from services.user import UserService
from sqlalchemy.orm import Session
from config.config import oauth2_scheme


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)


def get_auth_service(
    user_service: UserService = Depends(get_user_service),
) -> AuthService:
    return AuthService(
        user_service=user_service,
    )

def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    user_service: Annotated[UserService, Depends(get_user_service)]
) -> User:
    print("Token received in get_current_user:", token)  # Debugging line
    email = TokenService.verify_access_token(token)
    user = user_service.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
