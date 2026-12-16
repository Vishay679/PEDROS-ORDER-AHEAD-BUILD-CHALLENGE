
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# Find the backend directory, then locate its .env file.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8"
    )


settings = Settings()
