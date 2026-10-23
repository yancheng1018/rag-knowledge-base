from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "rag-knowledge-base"
    debug: bool = False

    embedding_api_key: str = ""
    embedding_base_url: str = "http://localhost:11434/v1"
    embedding_model: str = "qwen3-embedding:0.6b"
    embedding_dimensions: int = 1024
    embedding_batch_size: int = 32
    embedding_timeout_seconds: float = 30.0
    chunk_size: int = 800
    chunk_overlap: int = 120
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "knowledge_base"
    max_upload_bytes: int = 20 * 1024 * 1024


settings = Settings()
