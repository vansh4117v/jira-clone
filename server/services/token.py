from datetime import datetime, timedelta, timezone

import jwt

from config.settings import settings
from exceptions.exceptions import UnauthorizedError


class TokenService:
    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode,
            settings.secret_key.get_secret_value(),
            algorithm=settings.algorithm,
        )
        return encoded_jwt

    @staticmethod
    def decode_access_token(token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                settings.secret_key.get_secret_value(),
                algorithms=[settings.algorithm],
            )
            return payload
        except jwt.InvalidTokenError:
            raise UnauthorizedError(
                "Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

    @staticmethod
    def verify_access_token(token: str) -> str:
        payload = TokenService.decode_access_token(token)
        email: str = payload.get("sub")
        if email is None:
            raise UnauthorizedError(
                "Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return email
