AI Teaching Assistant - Frontend

1. Keep your FastAPI backend running at http://127.0.0.1:8000
2. Add CORS middleware to backend/app/main.py (instructions below).
3. Open this frontend folder in VS Code.
4. Open index.html with VS Code Live Server (recommended), or any local static server.
5. Register/login. Teacher role can upload PDFs. Students can ask questions.

CORS setup:
In backend/app/main.py add this import:
from fastapi.middleware.cors import CORSMiddleware

After app = FastAPI(...), add:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Restart backend after saving.

API endpoints expected:
POST /auth/register
POST /auth/login
POST /documents/upload
GET /documents/my-documents
POST /documents/{document_id}/process
POST /chat/ask

Note: For a real deployment, replace allow_origins=["*"] with your exact frontend origin.
