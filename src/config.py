import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "vectorstore/chroma_db")
SQLITE_DB_PATH = os.getenv("SQLITE_DB_PATH", "data/dynamic/parking.db")
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "4"))
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001")
MCP_API_KEY = os.getenv("MCP_API_KEY", "parking-mcp-secret-key")
CONFIRMED_RESERVATIONS_FILE = os.getenv("CONFIRMED_RESERVATIONS_FILE", "data/confirmed_reservations.txt")

STATIC_DATA_DIR = "data/static"
COLLECTION_NAME = "parking_knowledge"
