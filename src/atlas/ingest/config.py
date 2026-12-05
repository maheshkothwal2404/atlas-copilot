from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load REST and OpenAI settings from environment variables and `.env`."""

    api_url: str = ""
    api_key: str = Field(default="", validation_alias="ATLAS_REST_API_KEY")
    api_timeout: float = 10
    api_max_retries: int = 3
    openai_api_key: str = Field(default="", validation_alias="ATLAS_API_KEY")
    openai_model: str = "o4-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ATLAS_",
        extra="ignore",
    )


settings = Settings()
