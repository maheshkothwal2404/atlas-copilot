from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load REST and OpenAI settings from environment variables and `.env`."""

    api_url: str = ""
    api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="ATLAS_REST_API_KEY",
    )
    api_timeout: float = 10
    api_max_retries: int = 3
    openai_api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="ATLAS_API_KEY",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="ATLAS_LLM_MODEL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ATLAS_",
        extra="ignore",
    )


settings = Settings()
