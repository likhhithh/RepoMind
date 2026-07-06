from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import AnyHttpUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    name: str = "RepoMind"
    env: Literal["development", "staging", "production"] = "development"
    debug: bool = True
    secret_key: str = Field(min_length=32)
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    api_v1_prefix: str = "/api/v1"

    model_config = SettingsConfigDict(env_prefix="APP_")


class CORSSettings(BaseSettings):
    origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    allow_credentials: bool = True
    allow_methods: list[str] = ["*"]
    allow_headers: list[str] = ["*"]

    model_config = SettingsConfigDict(env_prefix="CORS_")

    @field_validator("origins", mode="before")
    @classmethod
    def parse_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            return json.loads(v)
        return v


class JWTSettings(BaseSettings):
    secret_key: str = Field(min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    model_config = SettingsConfigDict(env_prefix="JWT_")


class PostgresSettings(BaseSettings):
    host: str = "localhost"
    port: int = 5432
    db: str = "repomind"
    user: str = "repomind"
    password: str = "repomind_secret"
    database_url: str = ""
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    echo_sql: bool = False

    model_config = SettingsConfigDict(env_prefix="POSTGRES_")

    @model_validator(mode="after")
    def build_url(self) -> PostgresSettings:
        if not self.database_url:
            self.database_url = (
                f"postgresql+asyncpg://{self.user}:{self.password}"
                f"@{self.host}:{self.port}/{self.db}"
            )
        return self


class Neo4jSettings(BaseSettings):
    uri: str = "bolt://localhost:7687"
    user: str = "neo4j"
    password: str = "neo4j_secret"
    database: str = "neo4j"
    max_connection_pool_size: int = 50
    connection_timeout: int = 30

    model_config = SettingsConfigDict(env_prefix="NEO4J_")


class QdrantSettings(BaseSettings):
    host: str = "localhost"
    port: int = 6333
    grpc_port: int = 6334
    api_key: str = ""
    use_grpc: bool = False
    timeout: int = 30

    model_config = SettingsConfigDict(env_prefix="QDRANT_")


class RedisSettings(BaseSettings):
    host: str = "localhost"
    port: int = 6379
    password: str = ""
    db: int = 0
    url: str = ""
    max_connections: int = 20
    decode_responses: bool = True
    conversation_ttl: int = 86400     # 24 hours
    cache_ttl: int = 3600             # 1 hour

    model_config = SettingsConfigDict(env_prefix="REDIS_")

    @model_validator(mode="after")
    def build_url(self) -> RedisSettings:
        if not self.url:
            auth = f":{self.password}@" if self.password else ""
            self.url = f"redis://{auth}{self.host}:{self.port}/{self.db}"
        return self


class LLMSettings(BaseSettings):
    provider: Literal["ollama", "vllm", "openai", "anthropic"] = "ollama"
    base_url: str = "http://localhost:11434"
    api_key: str = ""
    default_model: str = "codellama:13b"
    embedding_model: str = "nomic-embed-text"
    max_tokens: int = 4096
    temperature: float = 0.1
    timeout: int = 120
    max_retries: int = 3

    model_config = SettingsConfigDict(env_prefix="LLM_")


class EmbeddingSettings(BaseSettings):
    provider: Literal["sentence-transformers", "ollama", "openai"] = "sentence-transformers"
    model: str = "nomic-ai/nomic-embed-text-v1.5"
    dimension: int = 768
    batch_size: int = 32
    device: Literal["cpu", "cuda", "mps"] = "cpu"
    normalize: bool = True
    cache_dir: str = "./models"

    model_config = SettingsConfigDict(env_prefix="EMBEDDING_")


class IngestionSettings(BaseSettings):
    repos_base_path: Path = Path("./repos")
    github_token: str = ""
    max_repo_size_mb: int = 500
    workers: int = 2
    ignored_dirs: list[str] = [
        ".git", "node_modules", "__pycache__", ".venv", "venv",
        "env", "dist", "build", "target", ".gradle", ".mvn",
        "vendor", "bin", "obj", ".idea", ".vscode",
    ]
    ignored_extensions: list[str] = [
        ".pyc", ".pyo", ".class", ".o", ".a", ".so", ".dll", ".exe",
        ".bin", ".pkl", ".pt", ".onnx", ".jpg", ".jpeg", ".png",
        ".gif", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".eot",
        ".zip", ".tar", ".gz", ".rar", ".7z", ".pdf", ".lock",
    ]
    max_file_size_kb: int = 512

    model_config = SettingsConfigDict(env_prefix="INGESTION_")


class RetrievalSettings(BaseSettings):
    top_k: int = 20
    reranker_top_k: int = 5
    hybrid_alpha: Annotated[float, Field(ge=0.0, le=1.0)] = 0.6
    graph_depth: int = 3
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    enable_reranking: bool = True
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    model_config = SettingsConfigDict(env_prefix="RETRIEVAL_")


class LoggingSettings(BaseSettings):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    format: Literal["json", "console"] = "json"
    file: str = "logs/repomind.log"
    rotation: str = "100 MB"
    retention: str = "30 days"

    model_config = SettingsConfigDict(env_prefix="LOG_")


class MonitoringSettings(BaseSettings):
    prometheus_enabled: bool = True
    prometheus_port: int = 9090
    otlp_endpoint: str = ""
    service_name: str = "repomind"

    model_config = SettingsConfigDict(env_prefix="")


class Settings(BaseSettings):
    app: AppSettings = Field(default_factory=AppSettings)
    cors: CORSSettings = Field(default_factory=CORSSettings)
    jwt: JWTSettings = Field(default_factory=JWTSettings)
    postgres: PostgresSettings = Field(default_factory=PostgresSettings)
    neo4j: Neo4jSettings = Field(default_factory=Neo4jSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
