from pydantic import ConfigDict, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")
    database_url: str = "sqlite:///./test.db"
    secret_key: SecretStr = SecretStr("defaultsecretkey123")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    smtp_username: str = "noreply@example.com"
    smtp_password: SecretStr = SecretStr("defaultpassword")
    smtp_port: int = 587
    smtp_server: str = "smtp.gmail.com"
    frontend_url: str = "http://localhost:4200"

settings = Settings()