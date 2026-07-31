from fastapi import HTTPException

from schemas.user import AuthResponse, Token, UserCreate
from services.hashing import HashingService
from services.token import TokenService
from services.user import UserService


class AuthService:
    def __init__(self, user_service: UserService):
        self.user_service = user_service

    def authenticate_user(self, email: str, password: str) -> AuthResponse:
        user = self.user_service.get_user_by_email(email)
        if not user or not HashingService.verify_password(password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        access_token = TokenService.create_access_token(data={"sub": user.email})
        return Token(access_token=access_token, token_type="bearer")

    def register_user(self, user_data: UserCreate) -> AuthResponse:
        existing_user = self.user_service.get_user_by_email(user_data.email)
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        hashed_password = HashingService.hash_password(user_data.password)
        user_data = UserCreate(email=user_data.email, password=hashed_password, name=user_data.name)
        user = self.user_service.create_user(user_data)
        access_token = TokenService.create_access_token(data={"sub": user.email})
        return AuthResponse(
            token=Token(access_token=access_token, token_type="bearer"), user=user
        )
