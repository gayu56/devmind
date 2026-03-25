from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "DevMind MVP"
    environment: str = "development"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    pageindex_api_key: str = ""
    pageindex_base_url: str = ""
    embedding_model: str = "text-embedding-3-small"
    llm_model: str = "openai/gpt-4o-mini"
    sqlite_path: str = "devmind.db"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "devmind_chunks"
    max_retries: int = 2
    task_timeout_seconds: int = 180


settings = Settings()
