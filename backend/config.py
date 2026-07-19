from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    llm_provider: Literal["ollama", "openai"] = "ollama"

    ollama_model: str = "qwen2.5:7b"
    ollama_base_url: str = "http://localhost:11434"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = ""

    chroma_dir: str = "./data/chroma"
    upload_dir: str = "./data/uploads"
    collection_name: str = "paper_literature_rag"

    chunk_size: int = 1000
    chunk_overlap: int = 180
    retriever_top_k: int = 5

    @property
    def chroma_path(self) -> Path:
        return Path(self.chroma_dir)

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    return settings
