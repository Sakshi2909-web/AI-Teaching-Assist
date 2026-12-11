
import os
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from google import genai

from app.auth import get_current_user
from app.models import User
from app.services.embeddings import generate_query_embedding
from app.services.vector_store import search_similar_chunks

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

router = APIRouter(prefix="/chat", tags=["AI Chat"])


class ChatRequest(BaseModel):
    question: str


@router.post("/ask")
def ask_question(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    try:
        question = request.question.strip()

        if not question:
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty"
            )

        # 1. Generate query embedding
        query_embedding = generate_query_embedding(question)

        # 2. Search relevant PDF chunks in Pinecone
        search_results = search_similar_chunks(
            query_embedding=query_embedding,
            top_k=5
        )

        if not search_results:
            return {
                "question": question,
                "answer": "I could not find relevant information in the uploaded documents.",
                "sources": []
            }

        # 3. Prepare context from retrieved chunks
        context = "\n\n".join(
            [item["text"] for item in search_results]
        )

        # 4. Generate answer using Gemini
        prompt = f"""
        You are an AI Teaching Assistant.

        Answer the student's question using only the
        information provided in the context below.

        If the answer is not available in the context,
        clearly say that the uploaded documents do not
        contain this information.

        Context:
        {context}

        Student Question:
        {question}

        Answer:
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return {
            "question": question,
            "answer": response.text,
            "sources": [
                {
                    "document_id": item["document_id"],
                    "chunk_index": item["chunk_index"],
                    "score": item["score"]
                }
                for item in search_results
            ]
        }

    except HTTPException:
        raise

    except Exception as error:
        print("Chat error:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Unable to generate answer"
        )
