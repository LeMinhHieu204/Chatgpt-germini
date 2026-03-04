import os
import uuid
from typing import Optional

import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

app = FastAPI(title="Gemini Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    user_message: dict
    assistant_message: dict


def get_supabase() -> Client:
    if not SUPABASE_URL or SUPABASE_URL.startswith("YOUR_"):
        raise HTTPException(status_code=500, detail="SUPABASE_URL is not configured")
    if not SUPABASE_KEY or SUPABASE_KEY.startswith("YOUR_"):
        raise HTTPException(status_code=500, detail="SUPABASE_KEY is not configured")
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def create_session(supabase: Client) -> str:
    session_id = str(uuid.uuid4())
    result = supabase.table("chat_sessions").insert({"id": session_id}).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create session")
    return session_id


def save_message(supabase: Client, session_id: str, role: str, content: str):
    payload = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "role": role,
        "content": content,
    }
    result = supabase.table("messages").insert(payload).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail=f"Failed to save {role} message")
    return result.data[0]


def generate_gemini_response(prompt: str) -> str:
    if not GEMINI_API_KEY or GEMINI_API_KEY.startswith("YOUR_"):
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY not configured. Add the key in backend/.env.",
        )

    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content(prompt)
    return (response.text or "").strip() or "I could not generate a response."


@app.get("/")
def root():
    return {"status": "ok", "message": "Gemini Chat Backend is running"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "supabase_configured": bool(SUPABASE_URL and SUPABASE_KEY and not SUPABASE_URL.startswith("YOUR_")),
        "gemini_configured": bool(GEMINI_API_KEY and not GEMINI_API_KEY.startswith("YOUR_")),
    }


@app.get("/sessions")
def list_sessions():
    supabase = get_supabase()
    result = (
        supabase.table("chat_sessions")
        .select("id,created_at")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    supabase = get_supabase()
    result = (
        supabase.table("messages")
        .select("id,session_id,role,content,created_at")
        .eq("session_id", session_id)
        .order("created_at", desc=False)
        .execute()
    )
    return result.data or []


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    supabase = get_supabase()
    session_id = payload.session_id or create_session(supabase)

    user_message = save_message(supabase, session_id, "user", payload.message)
    assistant_text = generate_gemini_response(payload.message)
    assistant_message = save_message(supabase, session_id, "assistant", assistant_text)

    return ChatResponse(
        session_id=session_id,
        user_message=user_message,
        assistant_message=assistant_message,
    )
