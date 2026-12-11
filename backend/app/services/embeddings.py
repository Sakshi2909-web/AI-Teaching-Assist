
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("GOOGLE_API_KEY is missing in .env")

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-embedding-001"


def generate_embedding(text):
    """Generate vector embedding for a text chunk."""

    if not text or not text.strip():
        raise ValueError("Text cannot be empty")

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=3072
        )
    )

    return response.embeddings[0].values


def generate_embeddings(text_chunks):
    """Generate embeddings for multiple text chunks."""

    if not text_chunks:
        return []

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=text_chunks,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=3072
        )
    )

    return [item.values for item in response.embeddings]


def generate_query_embedding(query):
    """Generate embedding for user's search query."""

    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=3072
        )
    )

    return response.embeddings[0].values


def generate_query_embedding(text):
    if not text or not text.strip():
        raise ValueError("Query text cannot be empty")

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=3072
        )
    )

    return response.embeddings[0].values
