from pydantic import Field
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
    qdrant_api_key: str = ""  # 空=无鉴权；公开实例填 Qdrant 只读 key
    qdrant_collection: str = "knowledge_base"
    read_only: bool = False  # 只读实例：写端点 403、静态页用 static_public/、关 docs
    retrieval_top_k: int = Field(default=5, ge=1)  # 最终返回结果数
    retrieval_candidates: int = Field(
        default=20, ge=1
    )  # 送 rerank 的向量检索候选池大小
    retrieval_dedup_enabled: bool = True  # 检索近重去重 + 每 doc 配额；关=旧行为
    rerank_enabled: bool = True  # 进程内 fastembed，无外部依赖，默认开
    rerank_model: str = "BAAI/bge-reranker-base"  # fastembed cross-encoder 模型名
    alias_table_path: str = "corpus/sanguo-aliases.json"  # 别名表（alias→canonical JSON）；加载失败空表检索不 500
    generation_api_key: str = ""
    generation_base_url: str = (
        "http://localhost:11434/v1"  # 本地 Ollama 默认；云端换 .env
    )
    generation_model: str = (
        "qwen2.5:latest"  # 2026-10-30 降档：qwen3.5:9b 超 60s 超时且卡机
    )
    generation_timeout_seconds: float = 60.0  # 默认 60s
    mcp_server_command: str = "uvx"
    mcp_server_args: str = "duckduckgo-mcp-server"
    mcp_server_env: str = "DDG_REGION=cn-zh"  # 逗号分隔 KEY=VALUE
    mcp_tool_timeout_seconds: float = 60.0  # 覆盖 uvx 首次下载；常态调用远低于此
    agent_tool_allowlist: str = "search"  # 逗号分隔；agent 模式仅暴露白名单工具
    max_upload_bytes: int = 20 * 1024 * 1024


settings = Settings()
