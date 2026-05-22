from django.conf import settings
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

COLLECTION = settings.QDRANT_COLLECTION_NAME

def get_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)

def ensure_collection(client: QdrantClient) -> None:
    existing = {c.name for c in client.get_collections().collections}
    if COLLECTION not in existing:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(
                size=settings.EMBEDDING_DIMENSIONS,
                distance=Distance.COSINE,
            ),
        )

def upsert_points(client: QdrantClient, points: list[PointStruct]) -> None:
    client.upsert(collection_name=COLLECTION, points=points)

def search(client: QdrantClient, vector: list[float], document_id: str, limit: int = 3):
    results = client.query_points(
        collection_name=COLLECTION,
        query=vector,
        limit=limit,
        query_filter=Filter(
            must=[FieldCondition(
                key='document_id', match=MatchValue(value=document_id))]
        ),
    )
    return results.points

def delete_by_document(client: QdrantClient, document_id: str) -> None:
    client.delete(
        collection_name=COLLECTION,
        points_selector=Filter(
            must=[FieldCondition(
                key='document_id', match=MatchValue(value=document_id))]
        ),
    )
