
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.chat import router as chat_router
from app.routes.quiz import router as quiz_router
from app.routes.users import router as user_router
from app.routes.documents import router as document_router

from app.database import Base, engine
from app.models import User, Document


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI application
app = FastAPI(
    title="AI Teaching Assistant",
    description="AI Powered Learning Platform",
    version="1.0.0"
)


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "https://ai-teaching-assistant-frontend-l8b8.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Register API Routers
app.include_router(user_router)
app.include_router(document_router)
app.include_router(chat_router)
app.include_router(quiz_router)


# Home Route
@app.get("/")
def home():
    return {
        "message": "AI Teaching Assistant is running!"
    }


# Health Check Route
@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
