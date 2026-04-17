"""
vector_store.py – Handles Pinecone index operations and embeddings using SentenceTransformers.
"""

import os
import uuid
import time
from typing import List, Any

from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME       = os.getenv("PINECONE_INDEX_NAME", "pdf-chatbot")
DIMENSION        = int(os.getenv("PINECONE_DIMENSION", "768"))

#Load embedding model (768-dim, FREE)
EMBED_MODEL = SentenceTransformer("BAAI/bge-base-en")

# Initialize Pinecone
pc = Pinecone(api_key=PINECONE_API_KEY)


# ── Ensure Index Exists ────────────────────────────────────────────────────────
def _ensure_index() -> Any:
    """Create Pinecone index if it doesn't exist; return the Index object."""
    existing = [idx.name for idx in pc.list_indexes()]

    if INDEX_NAME not in existing:
        pc.create_index(
            name=INDEX_NAME,
            dimension=DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )

        # Wait until ready
        while not pc.describe_index(INDEX_NAME).status["ready"]:
            time.sleep(1)

    return pc.Index(INDEX_NAME)


# ── Embedding Functions ────────────────────────────────────────────────────────
# def embed_texts(texts: List[str]) -> List[List[float]]:
#     """Return embeddings for multiple texts."""
#     return EMBED_MODEL.encode(texts, convert_to_list=True)
def embed_texts(texts: List[str]) -> List[List[float]]:
    embeddings = EMBED_MODEL.encode(texts)
    return embeddings.tolist()


# def embed_query(query: str) -> List[float]:
#     """Return embedding for a single query."""
#     return EMBED_MODEL.encode(query, convert_to_list=True)
def embed_query(query: str) -> List[float]:
    embedding = EMBED_MODEL.encode(query)
    return embedding.tolist()


# ── Index Operations ───────────────────────────────────────────────────────────
def clear_index() -> None:
    """Delete all vectors from the index."""
    try:
        index = _ensure_index()
        index.delete(delete_all=True)
    except Exception:
        pass


def upsert_chunks(chunks: List[str]) -> int:
    """Embed and store chunks in Pinecone."""
    index = _ensure_index()

    embeddings = embed_texts(chunks)

    vectors = []
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        vectors.append({
            "id": f"chunk-{uuid.uuid4().hex}",
            "values": emb,
            "metadata": {
                "text": chunk,
                "chunk_index": i
            },
        })

    # Batch upsert (faster)
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        index.upsert(vectors=vectors[i:i + batch_size])

    return len(vectors)


def query_index(query: str, top_k: int = 5) -> List[str]:
    """Retrieve top-k relevant chunks."""
    index = _ensure_index()

    query_emb = embed_query(query)

    results = index.query(
        vector=query_emb,
        top_k=top_k,
        include_metadata=True
    )

    return [match["metadata"]["text"] for match in results["matches"]]