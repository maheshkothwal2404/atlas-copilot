from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load REST API settings from environment variables and `.env`."""

    api_url: str = ""
    api_key: str = ""
    api_timeout: float = 10
    api_max_retries: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ATLAS_",
        extra="ignore",
    )


settings = Settings()
