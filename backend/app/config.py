"""Application configuration and environment settings."""

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Central configuration loaded from environment variables."""

    PROJECT_NAME: str = "SentinelDesk RAG — Enterprise IT & Security Knowledge Assistant"
    VERSION: str = "1.0.0"

    # Paths
    BASE_DIR: Path = BASE_DIR
    DATASET_DIR: Path = BASE_DIR / os.getenv("DATASET_DIR", "data/documents")
    METADATA_PATH: Path = BASE_DIR / os.getenv("METADATA_PATH", "data/metadata.json")
    STORAGE_DIR: Path = BASE_DIR / "storage"
    VECTOR_STORE_DIR: Path = BASE_DIR / os.getenv("CHROMA_PERSIST_DIR", "storage/vector_store")
    MANIFEST_PATH: Path = BASE_DIR / os.getenv("MANIFEST_PATH", "storage/index_manifest.json")
    EVAL_DIR: Path = BASE_DIR / "eval"
    EVAL_DATASET_PATH: Path = EVAL_DIR / "eval_dataset.json"
    EVAL_RESULTS_PATH: Path = EVAL_DIR / "eval_results.json"

    # Default LLM & Embedding Configuration (Azure OpenAI from .env)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "azure")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "gpt-4.1-mini")
    EMBED_MODEL: str = os.getenv("EMBED_MODEL", "text-embedding-3-small")

    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "v1")

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Chunking & Retrieval Defaults
    DEFAULT_CHUNK_SIZE: int = int(os.getenv("DEFAULT_CHUNK_SIZE", "600"))
    DEFAULT_CHUNK_OVERLAP: int = int(os.getenv("DEFAULT_CHUNK_OVERLAP", "100"))
    DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "5"))
    DEFAULT_MIN_SCORE: float = float(os.getenv("DEFAULT_MIN_SCORE", "0.25"))
    RRF_K: int = 60

    # Role-Based Access Control (RBAC) hierarchy
    ROLE_ACCESS_MAP: dict[str, set[str]] = {
        "employee": {"employee"},
        "it_staff": {"employee", "it_staff"},
        "security_admin": {"employee", "it_staff", "security_admin"},
    }

    UPLOAD_ALLOWED_ROLES: set[str] = {"it_staff", "security_admin"}
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".docx", ".md", ".txt", ".csv"}


settings = Settings()
