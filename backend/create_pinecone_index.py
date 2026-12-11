
import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

api_key = os.getenv("PINECONE_API_KEY")

if not api_key:
    raise ValueError("PINECONE_API_KEY missing in .env")

pc = Pinecone(api_key=api_key)

index_name = "ai-teaching-assistant-3072"

existing_indexes = pc.list_indexes().names()

if index_name not in existing_indexes:

    pc.create_index(
        name=index_name,
        dimension=3072,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        )
    )

    print("Pinecone index creation requested!")

else:
    print("Index already exists!")

print("Waiting for index readiness...")

while not pc.describe_index(index_name).status["ready"]:
    import time
    time.sleep(2)

print("Index is READY!")

details = pc.describe_index(index_name)

print("Index name:", details.name)
print("Dimensions:", details.dimension)
