import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from connect_memory_with_llm import build_rag_chain

load_dotenv()

app = FastAPI(title="Madar Dashboard Bot API", version="1.0.0")

# ── CORS ─────────────────────────────────────────────────────────────────────
# اسمح لتطبيق Laravel + React بالاتصال بالـ API
# عدّل الـ origins حسب دومين تطبيقك الفعلي
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",       # React dev server
        "http://localhost:8080",       # Laravel dev server
        "https://madar.tadproducts.xyz",  # Production domain
        "*",                           # أزل هذا في Production واستبدله بدومينك
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── تهيئة RAG chain عند بدء التشغيل ─────────────────────────────────────────
try:
    rag_chain = build_rag_chain()
    print("✅ RAG chain initialized successfully.")
except Exception as e:
    print(f"❌ Error initializing RAG chain: {e}")
    rag_chain = None


# ── Models ───────────────────────────────────────────────────────────────────
class QuestionRequest(BaseModel):
    question: str


class AnswerResponse(BaseModel):
    answer: str
    status: str = "ok"


# ── Endpoints ────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "Madar Bot API is running 🤖", "status": "ok"}


@app.get("/health")
def health():
    return {
        "status": "ok" if rag_chain else "degraded",
        "rag_ready": rag_chain is not None,
    }


@app.post("/chat", response_model=AnswerResponse)
async def chat_endpoint(request: QuestionRequest):
    if not rag_chain:
        raise HTTPException(
            status_code=503,
            detail="Bot engine not initialized. Run create_memory_for_llm.py first.",
        )

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        response = rag_chain.invoke({"input": request.question})

        answer = None
        if isinstance(response, dict):
            answer = (
                response.get("answer")
                or response.get("output_text")
                or response.get("text")
            )
        elif hasattr(response, "content"):
            answer = response.content
        else:
            answer = str(response)

        if not answer or answer.strip() == "":
            answer = "عذراً، لم أستطع العثور على إجابة. حاول إعادة صياغة سؤالك."

        return AnswerResponse(answer=answer.strip())

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
