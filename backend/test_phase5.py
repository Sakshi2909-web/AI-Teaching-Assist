
from app.services.embeddings import generate_embedding
from app.services.vector_store import get_index_stats

print("Testing Gemini Embeddings...")

vector = generate_embedding(
    "Machine Learning enables computers to learn from data."
)

print("Embedding generated successfully!")
print("Vector dimensions:", len(vector))

print("\nTesting Pinecone connection...")

stats = get_index_stats()

print("Pinecone connected successfully!")
print("Index dimensions:", stats.dimension)
print("Existing vector count:", stats.total_vector_count)

if len(vector) != stats.dimension:
    raise ValueError("Embedding and Pinecone dimensions do not match!")

print("\nPhase 5 services are working!")
