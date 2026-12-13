import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env", override=True, encoding="utf-8-sig")
BASE_DIR = Path(__file__).parent
KB_DIR = BASE_DIR / "knowledge_base"
VECTOR_DIR = BASE_DIR / "vector_store"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
EMBED_MODEL = "gemini-embedding-001"

CHUNK_SIZE = 800       # max characters per chunk
CHUNK_OVERLAP = 120    # overlap between consecutive chunks
TOP_K = 4
MAX_FILE_BYTES = 200 * 1024
SUPPORTED = {".py": "python", ".java": "java"}
LLM_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
