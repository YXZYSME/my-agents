"""Pydantic settings for application configuration."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings


class LLMSettings(BaseSettings):
    """LLM provider configuration."""

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    default_model: str = "gpt-4o"
    default_temperature: float = 0.0
    default_max_tokens: int = 4096

    model_config = {"env_prefix": "", "extra": "ignore"}


class ToolSettings(BaseSettings):
    """External tool API configuration."""

    tavily_api_key: str = ""
    serper_api_key: str = ""

    model_config = {"env_prefix": "", "extra": "ignore"}


class InfraSettings(BaseSettings):
    """Infrastructure service configuration."""

    redis_url: str = "redis://localhost:6379"
    database_url: str = "postgresql://postgres:postgres@localhost:5432/agents"
    chroma_host: str = "localhost"
    chroma_port: int = 8000

    model_config = {"env_prefix": "", "extra": "ignore"}


class ObservabilitySettings(BaseSettings):
    """Observability and tracing configuration."""

    langchain_api_key: str = ""
    langchain_tracing_v2: bool = True
    langchain_project: str = "agentic-monorepo"
    log_level: str = "INFO"

    model_config = {"env_prefix": "", "extra": "ignore"}


class Settings(BaseSettings):
    """Root application settings.

    Loads configuration from environment variables and .env files.
    Nested settings classes handle domain-specific configuration.

    Example:
        settings = Settings()
        print(settings.environment)
        print(settings.llm.default_model)
    """

    environment: str = "development"
    max_tokens_budget: int = 100_000
    max_cost_budget: float = 5.00

    llm: LLMSettings = Field(default_factory=LLMSettings)
    tools: ToolSettings = Field(default_factory=ToolSettings)
    infra: InfraSettings = Field(default_factory=InfraSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)

    model_config = {"env_prefix": "", "env_file": ".env", "extra": "ignore"}
