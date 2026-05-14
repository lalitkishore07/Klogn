from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the local-first assistant."""

    app_name: str = "klogn"
    repo_storage_dir: Path = Path("repo_storage")
    vector_store_dir: Path = Path("vector_store")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "deepseek-coder"
    ollama_fallback_models: list[str] = ["codellama", "mistral"]
    chunk_size: int = 1400
    chunk_overlap: int = 180
    retrieval_top_k: int = 4
    request_timeout_seconds: int = 120
    allowed_extensions: set[str] = {".py", ".js", ".ts", ".java", ".cpp"}

    model_config = SettingsConfigDict(env_prefix="CBA_", env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
