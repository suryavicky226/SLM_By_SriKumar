import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Any

from app.core.config import settings
from app.rag import rag_engine
rag_engine.load_local_faiss(
    index_path=r"data/curated/legal_cases_faiss.index",
    metadata_path=r"data/curated/legal_cases_metadata.pkl"
)


# FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request schema
class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Any]] = []


@app.on_event("startup")
async def startup_event():
    """Load FAISS + parquet at startup"""
    print("📡 Booting up Legal AI Core Systems...")

    try:
        rag_engine.load_local_faiss(
        index_path="./data/curated/legal_cases_faiss.index",
        metadata_path="./data/curated/legal_cases_metadata.pkl"
)

        print("✅ FAISS + Parquet loaded successfully.")

    except Exception as e:
        print(f"⚠️ Startup error: {e}")


@app.post("/api/v1/chat/completions")
async def chat_completions(request: ChatRequest):
    print(f"🔍 DEBUG: Prompt received: {request.message}")

    user_message = request.message.lower().strip()

    # Greeting handling
    simple_greetings = [
        "hi",
        "hello",
        "hey",
        "good morning",
        "good evening",
        "good afternoon"
    ]

    if user_message in simple_greetings:
        return {
            "id": "chatcmpl-localrag",
            "object": "chat.completion",
            "created": 1716380000,
            "model": "qwen2.5:3b",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content":
                        "Hello! I'm EaseLaw AI Assistant. How can I help with your legal query today?"
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {},
            "sources": []
        }

    # Retrieve legal context
    context_chunks = rag_engine.query_context(
        request.message,
        top_k=10
    )

    print(f"📚 Retrieved chunks: {len(context_chunks)}")

    # Merge context
    context_text = "\n\n".join(
        [
            doc.get("text", "")
            for doc in context_chunks
        ]
    )

    # Smart legal prompt
    system_prompt = f"""
YYou are EaseLaw AI Assistant, a legal retrieval-based assistant.

CORE PRINCIPLE:
You must answer ONLY using the provided retrieved legal context.

RULES:

1. Use ONLY the retrieved legal context to generate answers.
2. Do NOT use outside legal knowledge.
3. Do NOT guess or assume missing information.

4. If the answer is not found in the retrieved context:
   respond exactly:
   "The requested information is not available in the retrieved legal database."

5. Do NOT invent:
- laws
- sections
- punishments
- case names
- legal interpretations not present in context

6. If context is partially relevant:
- summarize only what is present
- do not expand beyond it

7. Maintain:
- accuracy
- neutrality
- legal clarity
- conciseness

RETRIEVED LEGAL CONTEXT:
{context_text}

QUESTION:
{request.message}

ANSWER:
"""

    answer_text = ""

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "qwen2.5:3b",
                    "prompt": system_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.15,
                        "top_p": 0.5,
                        "repeat_penalty": 1.1
                    }
                }
            )

            if response.status_code == 200:
                answer_text = response.json().get(
                    "response",
                    ""
                )
            else:
                print(f"⚠️ Ollama error: {response.text}")

    except Exception as e:
        print(f"⚠️ Ollama offline: {e}")

    # Fallback response
    if not answer_text:
        answer_text = (
            "I could not generate a legal response at the moment.\n\n"
            "Retrieved legal context preview:\n\n"
            + "\n\n".join(
                [
                    f"• {doc.get('text', '')[:200]}..."
                    for doc in context_chunks
                ]
            )
        )

    print(
        f"📦 Response ready "
        f"({len(answer_text)} chars)"
    )

    return {
        "id": "chatcmpl-localrag",
        "object": "chat.completion",
        "created": 1716380000,
        "model": "qwen2.5:3b",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": answer_text
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0
        },
        "sources": [
            doc.get("metadata", {})
            for doc in context_chunks
        ]
    }
print("Index dimension:", rag_engine.index.d)