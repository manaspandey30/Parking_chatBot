"""
Vector retriever: loads the persisted ChromaDB and performs similarity search.
"""

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from src.config import CHROMA_PERSIST_DIR, COLLECTION_NAME, EMBEDDING_MODEL, TOP_K_RESULTS

_vectorstore: Chroma | None = None


def _get_vectorstore() -> Chroma:
    global _vectorstore
    if _vectorstore is None:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        _vectorstore = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=CHROMA_PERSIST_DIR,
        )
    return _vectorstore


def retrieve(query: str, k: int = TOP_K_RESULTS) -> list[Document]:
    """Return top-k relevant documents for the given query."""
    store = _get_vectorstore()
    return store.similarity_search(query, k=k)


def retrieve_with_scores(query: str, k: int = TOP_K_RESULTS) -> list[tuple[Document, float]]:
    """Return top-k docs with their similarity scores (used by evaluator)."""
    store = _get_vectorstore()
    return store.similarity_search_with_score(query, k=k)
