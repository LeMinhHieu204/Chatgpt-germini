# Gemini Chat App (React + FastAPI + Supabase)

## Project Structure

- `backend/` - FastAPI API + Gemini + Supabase integration
- `frontend/` - React + Vite + Tailwind chat UI

## Supabase Setup

Run `backend/schema.sql` in your Supabase SQL editor:

- `chat_sessions` table
- `messages` table

## Environment Setup

Edit `backend/.env`:

```env
SUPABASE_URL=YOUR_SUPABASE_URL
SUPABASE_KEY=YOUR_SUPABASE_KEY
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

Until real keys are added, Gemini calls are blocked by backend validation.

## Run Backend

```bash
cd backend
.venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

## Run Frontend

```bash
cd frontend
npx vite --host 0.0.0.0 --port 5173
```

## API Endpoints

- `POST /chat` - send user message, get Gemini response, save both messages
- `GET /sessions` - list chat sessions
- `GET /sessions/{session_id}/messages` - load messages for a session
- `GET /health` - check config status
