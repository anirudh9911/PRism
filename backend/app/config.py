from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str
    github_token: str
    github_webhook_secret: str

    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "postgresql+asyncpg://prism:prism@localhost:5432/prism"

    app_env: str = "development"
    llm_model: str = "claude-sonnet-4-6"


settings = Settings()
