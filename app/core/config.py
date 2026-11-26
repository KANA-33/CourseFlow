from functools import lru_cache
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    openai_api_key: SecretStr | None = None
    # Local-only default. Configure DATABASE_URL explicitly in hosted deployments.
    database_url: str = (
        "postgresql+psycopg://courseflow:courseflow_local@localhost:5432/courseflow"
    )
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
