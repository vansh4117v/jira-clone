from exceptions.exceptions import BadRequestError, UnauthorizedError
from models.user import User
from schemas.user import UserCreate
from services.hashing import HashingService
from services.token import TokenService
from services.user import UserService


class AuthService:
    def __init__(self, user_service: UserService):
        self.user_service = user_service

    def authenticate_user(self, email: str, password: str) -> tuple[User, str]:
        user = self.user_service.get_user_by_email(email)
        if not user or not HashingService.verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        token = TokenService.create_access_token(data={"sub": user.email})
        return user, token

    def register_user(self, user_data: UserCreate) -> tuple[User, str]:
        existing_user = self.user_service.get_user_by_email(user_data.email)
        if existing_user:
            raise BadRequestError("Email already registered")
        hashed_password = HashingService.hash_password(user_data.password)
        user_data = UserCreate(email=user_data.email, password=hashed_password, name=user_data.name)
        user = self.user_service.create_user(user_data)
        token = TokenService.create_access_token(data={"sub": user.email})
        return user, token
