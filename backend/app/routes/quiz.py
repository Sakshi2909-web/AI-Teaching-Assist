
import os
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from google import genai

from app.database import get_db
from app.models import Document, User
from app.auth import get_current_user
from app.services.embeddings import generate_query_embedding
from app.services.vector_store import index

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

router = APIRouter(
    prefix="/quiz",
    tags=["Quiz"]
)


class QuizRequest(BaseModel):
    document_id: int
    number_of_questions: int = Field(
        default=5,
        ge=1,
        le=10
    )


@router.post("/generate")
def generate_quiz(
    data: QuizRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Only students can generate quizzes
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can generate quizzes"
        )

    # Check whether PDF exists
    document = db.query(Document).filter(
        Document.id == data.document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        # Create query embedding
        query_text = (
            "Find important topics, concepts, definitions "
            "and facts for generating a study quiz."
        )

        query_vector = generate_query_embedding(query_text)

        # Retrieve chunks belonging to selected PDF
        results = index.query(
            vector=query_vector,
            top_k=100,
            filter={
                "document_id": {
                    "$eq": str(data.document_id)
                }
            },
            include_metadata=True,
            namespace="ai-teaching-assistant"
        )

        chunks = []

        for match in results.matches:
            if match.metadata and match.metadata.get("text"):
                chunks.append(match.metadata["text"])

        if not chunks:
            raise HTTPException(
                status_code=404,
                detail="No processed content found for this PDF"
            )

        context = "\n".join(chunks)

        # Generate MCQ questions using Gemini
        prompt = f"""
You are an educational quiz generator.

Create exactly {data.number_of_questions} MCQ questions
using ONLY the PDF content provided below.

Rules:
1. Every question must have exactly 4 options.
2. Only one option must be correct.
3. Include the correct option index (0 to 3).
4. Include a short explanation.
5. Do not use information outside the PDF.
6. Return valid JSON only.

Required JSON format:

{{
    "questions": [
        {{
            "question": "Question text",
            "options": [
                "Option A",
                "Option B",
                "Option C",
                "Option D"
            ],
            "correct_option_index": 0,
            "explanation": "Explanation"
        }}
    ]
}}

PDF CONTENT:
{context}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            }
        )

        # Parse Gemini response
        raw_response = response.text

        if not raw_response:
            raise ValueError("Gemini returned an empty response")

        quiz_data = json.loads(raw_response)

        questions = quiz_data.get("questions", [])

        if len(questions) != data.number_of_questions:
            raise ValueError("Generated question count is incorrect")

        # Validate questions
        for question in questions:
            options = question.get("options", [])
            correct_index = question.get("correct_option_index")

            if len(options) != 4:
                raise ValueError("Each question must have 4 options")

            if not isinstance(correct_index, int) or not 0 <= correct_index < 4:
                raise ValueError("Invalid correct option index")

            if not question.get("question") or not question.get("explanation"):
                raise ValueError("Question or explanation is missing")

        return {
            "message": "Quiz generated successfully",
            "document_id": document.id,
            "filename": document.filename,
            "total_questions": len(questions),
            "questions": questions
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Quiz generation failed: {str(e)}"
        )
