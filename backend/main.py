import os
import uuid
import json
import subprocess
from pathlib import Path
from typing import Literal, Optional
from urllib import error, request

import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from google.api_core.exceptions import GoogleAPICallError, NotFound
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from supabase import Client, create_client
from supabase._sync.client import SupabaseException

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIST_DIR = BASE_DIR.parent / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST_DIR / "index.html"
FRONTEND_DIR = BASE_DIR.parent / "frontend"

app = FastAPI(title="AI Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    provider: Literal["gemini", "chatgpt"] = "gemini"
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
    try:
        return create_client(SUPABASE_URL, SUPABASE_KEY)
    except SupabaseException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Supabase config invalid: {str(e)}. Check SUPABASE_URL and SUPABASE_KEY in backend/.env",
        )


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

    candidate_models = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-flash-latest"]
    last_error = None

    for model_name in candidate_models:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            return text or "I could not generate a response."
        except NotFound as e:
            last_error = e
            continue
        except GoogleAPICallError as e:
            raise HTTPException(status_code=502, detail=f"Gemini API error: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected Gemini error: {str(e)}")

    raise HTTPException(
        status_code=502,
        detail=f"No compatible Gemini model found for this API key. Last error: {str(last_error)}",
    )


def generate_chatgpt_response(prompt: str) -> str:
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("YOUR_"):
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY not configured. Add the key in backend/.env.",
        )

    payload = json.dumps(
        {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")

    req = request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        raise HTTPException(status_code=502, detail=f"OpenAI API error: {detail}")
    except error.URLError as e:
        raise HTTPException(status_code=502, detail=f"OpenAI connection error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected OpenAI error: {str(e)}")

    try:
        text = body["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError, TypeError):
        raise HTTPException(status_code=502, detail="OpenAI API returned an unexpected response.")

    return text or "I could not generate a response."


def generate_assistant_response(provider: str, prompt: str) -> str:
    if provider == "chatgpt":
        return generate_chatgpt_response(prompt)
    return generate_gemini_response(prompt)


def ensure_frontend_build():
    if FRONTEND_INDEX.exists():
        return

    package_json = FRONTEND_DIR / "package.json"
    if not package_json.exists():
        return

    try:
        subprocess.run(
            ["npm", "run", "build"],
            cwd=FRONTEND_DIR,
            check=True,
        )
    except FileNotFoundError:
        print("Frontend build skipped: npm was not found on PATH.")
    except subprocess.CalledProcessError as exc:
        print(f"Frontend build failed with exit code {exc.returncode}.")


ensure_frontend_build()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "supabase_configured": bool(SUPABASE_URL and SUPABASE_KEY and not SUPABASE_URL.startswith("YOUR_")),
        "gemini_configured": bool(GEMINI_API_KEY and not GEMINI_API_KEY.startswith("YOUR_")),
        "openai_configured": bool(OPENAI_API_KEY and not OPENAI_API_KEY.startswith("YOUR_")),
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
    assistant_text = generate_assistant_response(payload.provider, payload.message)
    assistant_message = save_message(supabase, session_id, "assistant", assistant_text)

    return ChatResponse(
        session_id=session_id,
        user_message=user_message,
        assistant_message=assistant_message,
    )


if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")


@app.get("/", include_in_schema=False)
def serve_frontend():
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    return {"status": "ok", "message": "Frontend build not found. Run `npm run build` in frontend/."}


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend_routes(full_path: str):
    if full_path.startswith(("chat", "health", "sessions")):
        raise HTTPException(status_code=404, detail="Not found")

    requested_path = FRONTEND_DIST_DIR / full_path
    if FRONTEND_DIST_DIR.exists() and requested_path.is_file():
        return FileResponse(requested_path)
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    raise HTTPException(status_code=404, detail="Frontend build not found.")
