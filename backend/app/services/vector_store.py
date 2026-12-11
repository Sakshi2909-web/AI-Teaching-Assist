
import os
from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

if not PINECONE_API_KEY:
    raise ValueError("PINECONE_API_KEY is missing")

if not INDEX_NAME:
    raise ValueError("PINECONE_INDEX_NAME is missing")

pc = Pinecone(api_key=PINECONE_API_KEY)

index = pc.Index(INDEX_NAME)


def store_embeddings(
    chunks,
    embeddings,
    document_id
):
    """Store text chunks and their vectors in Pinecone."""

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count mismatch")

    vectors = []

    for i, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):

        vector_id = f"doc-{document_id}-chunk-{i}"

        vectors.append({
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "document_id": str(document_id),
                "chunk_index": i,
                "text": chunk
            }
        })

    if vectors:
        response = index.upsert(
            vectors=vectors,
            namespace="ai-teaching-assistant"
        )

        return {
            "stored_count": len(vectors),
            "response": str(response)
        }

    return {"stored_count": 0}


def get_index_stats():
    """Get Pinecone index statistics."""

    return index.describe_index_stats()


def search_similar_chunks(
    query_embedding,
    top_k=5
):
    """Search relevant PDF chunks using query embedding."""

    response = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        namespace="ai-teaching-assistant"
    )

    results = []

    for match in response["matches"]:
        results.append({
            "id": match["id"],
            "score": match["score"],
            "text": match["metadata"].get("text", ""),
            "document_id": match["metadata"].get("document_id"),
            "chunk_index": match["metadata"].get("chunk_index")
        })

    return results
