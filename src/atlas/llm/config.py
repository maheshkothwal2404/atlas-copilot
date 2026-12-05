from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    """Configure the LLM provider and request cost controls."""

    ATLAS_API_KEY: str = Field(default="", validation_alias="ATLAS_API_KEY")

    llm_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="ATLAS_LLM_MODEL",
    )

    llm_timeout: float = 10

    llm_max_retries: int = 2

    llm_max_output_tokens: int = 300

    llm_input_price_per_million: float = 0.15

    llm_output_price_per_million: float = 0.60

    llm_cost_cap_usd: float = 1.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ATLAS_",
        extra="ignore",
    )


settings = LLMSettings()
