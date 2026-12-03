from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "Example App"
    database_url: str = "postgresql+psycopg://app:app@localhost:5432/app"

    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")


settings = Settings()
