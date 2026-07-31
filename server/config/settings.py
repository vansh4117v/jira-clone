from pydantic import ConfigDict, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
  model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")
  database_url: str = "sqlite:///./test.db"
  secret_key: SecretStr
  algorithm: str = "HS256"
  access_token_expire_minutes: int = 30

settings = Settings()