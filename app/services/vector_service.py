import uuid
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
)
from app.config import get_settings

settings = get_settings()

# Load embedding model once (lazy singleton)
_encoder: SentenceTransformer | None = None


def get_encoder() -> SentenceTransformer:
    global _encoder
    if _encoder is None:
        _encoder = SentenceTransformer(settings.embedding_model)
    return _encoder


def get_qdrant() -> QdrantClient:
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


def ensure_collection():
    """Create collection if it doesn't exist."""
    client = get_qdrant()
    collections = [c.name for c in client.get_collections().collections]
    if settings.collection_name not in collections:
        client.create_collection(
            collection_name=settings.collection_name,
            vectors_config=VectorParams(
                size=settings.embedding_dimension,
                distance=Distance.COSINE,
            ),
        )


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks


def ingest_document(content: str, metadata: dict) -> tuple[str, int]:
    """Chunk, embed, and store a document. Returns (doc_id, num_chunks)."""
    client = get_qdrant()
    encoder = get_encoder()
    doc_id = str(uuid.uuid4())

    chunks = chunk_text(content)
    if not chunks:
        raise ValueError("Document produced no chunks")

    embeddings = encoder.encode(chunks).tolist()

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=emb,
            payload={
                "document_id": doc_id,
                "content": chunk,
                "chunk_index": i,
                **metadata,
            },
        )
        for i, (chunk, emb) in enumerate(zip(chunks, embeddings))
    ]

    client.upsert(collection_name=settings.collection_name, points=points)
    return doc_id, len(chunks)


def search_documents(query: str, top_k: int = 3) -> list[dict]:
    """Embed query and retrieve top-k similar chunks."""
    client = get_qdrant()
    encoder = get_encoder()

    query_vector = encoder.encode(query).tolist()

    results = client.query_points(
        collection_name=settings.collection_name,
        query=query_vector,
        limit=top_k,
        with_payload=True,
    )

    return [
        {
            "content": hit.payload.get("content", ""),
            "score": hit.score,
            "metadata": {
                k: v
                for k, v in hit.payload.items()
                if k not in ("content",)
            },
        }
        for hit in results.points
    ]


def check_vectordb_health() -> bool:
    """Check if Qdrant is reachable."""
    try:
        client = get_qdrant()
        client.get_collections()
        return True
    except Exception:
        return False
