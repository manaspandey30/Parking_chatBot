"""
One-time script: loads static JSON data, chunks it, embeds it, and persists to ChromaDB.
Run: python -m src.ingest
"""

import json
import os
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from src.config import STATIC_DATA_DIR, CHROMA_PERSIST_DIR, COLLECTION_NAME, EMBEDDING_MODEL


def load_parking_info(filepath: str) -> list[Document]:
    with open(filepath, "r") as f:
        data = json.load(f)

    docs = []

    for lot in data.get("parking_lots", []):
        content = (
            f"Parking Lot: {lot['name']}\n"
            f"Location: {lot['location']}\n"
            f"Total Spaces: {lot['total_spaces']}\n"
            f"Types Available: {', '.join(lot['available_types'])}\n"
            f"Description: {lot['description']}\n"
            f"Features: {', '.join(lot['features'])}\n"
            f"Rules: {'; '.join(lot['rules'])}"
        )
        docs.append(Document(
            page_content=content,
            metadata={"source": "parking_info", "lot_id": lot["id"], "category": "lot_details"}
        ))

    general = data.get("general_info", {})
    if general:
        content = (
            f"Operator: {general['operator']}\n"
            f"Contact Email: {general['contact_email']}\n"
            f"Contact Phone: {general['contact_phone']}\n"
            f"Payment Methods: {', '.join(general['payment_methods'])}\n"
            f"Reservation Policy: {general['reservation_policy']}\n"
            f"Refund Policy: {general['refund_policy']}"
        )
        docs.append(Document(
            page_content=content,
            metadata={"source": "parking_info", "category": "general_info"}
        ))

    return docs


def load_faq(filepath: str) -> list[Document]:
    with open(filepath, "r") as f:
        data = json.load(f)

    docs = []
    for item in data.get("faqs", []):
        content = f"Q: {item['question']}\nA: {item['answer']}"
        docs.append(Document(
            page_content=content,
            metadata={"source": "faq", "category": "faq"}
        ))
    return docs


def ingest_all():
    print("Loading static data...")
    docs = []
    docs += load_parking_info(os.path.join(STATIC_DATA_DIR, "parking_info.json"))
    docs += load_faq(os.path.join(STATIC_DATA_DIR, "faq.json"))

    print(f"Loaded {len(docs)} documents. Embedding and storing...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_PERSIST_DIR,
    )

    print(f"Ingestion complete. {len(docs)} documents stored in ChromaDB at '{CHROMA_PERSIST_DIR}'.")
    return vectorstore


if __name__ == "__main__":
    ingest_all()
