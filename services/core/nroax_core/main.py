import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import __version__, db
from .backends import get_backend

ALLOWED_SETTINGS = {"theme", "glass_quality", "language"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    await asyncio.to_thread(get_backend)  # загрузить модель заранее
    yield


app = FastAPI(title="Nroax Core", version=__version__, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:1420",
        "http://127.0.0.1:1420",
        "http://localhost:5173",
        "tauri://localhost",
        "http://tauri.localhost",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatCreate(BaseModel):
    title: str = ""


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


class SettingsUpdate(BaseModel):
    values: dict[str, str]


@app.get("/api/v1/health")
def health():
    backend = get_backend()
    return {
        "status": "ok",
        "version": __version__,
        "model": {"name": backend.name, "is_stub": backend.is_stub, "note": backend.note},
    }


@app.post("/api/v1/chats")
def create_chat(body: ChatCreate):
    with db.connect() as conn:
        cur = conn.execute("INSERT INTO chats (title) VALUES (?)", (body.title,))
        return {"id": cur.lastrowid, "title": body.title}


@app.get("/api/v1/chats")
def list_chats():
    with db.connect() as conn:
        rows = conn.execute("SELECT id, title, created_at FROM chats ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/v1/chats/{chat_id}/messages")
def list_messages(chat_id: int):
    with db.connect() as conn:
        if not conn.execute("SELECT 1 FROM chats WHERE id = ?", (chat_id,)).fetchone():
            raise HTTPException(404, "Чат не найден")
        rows = conn.execute(
            "SELECT id, role, content, created_at FROM messages WHERE chat_id = ? ORDER BY id",
            (chat_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/v1/chats/{chat_id}/messages")
async def send_message(chat_id: int, body: MessageCreate):
    with db.connect() as conn:
        chat = conn.execute("SELECT title FROM chats WHERE id = ?", (chat_id,)).fetchone()
        if not chat:
            raise HTTPException(404, "Чат не найден")
        conn.execute(
            "INSERT INTO messages (chat_id, role, content) VALUES (?, 'user', ?)",
            (chat_id, body.content),
        )
        if not chat["title"]:
            conn.execute("UPDATE chats SET title = ? WHERE id = ?", (body.content[:40], chat_id))
        history = [
            dict(r)
            for r in conn.execute(
                "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,)
            ).fetchall()
        ]

    backend = get_backend()

    async def stream():
        parts: list[str] = []
        try:
            async for piece in backend.generate_stream(history):
                parts.append(piece)
                yield f"data: {json.dumps({'token': piece}, ensure_ascii=False)}\n\n"
        except Exception as exc:  # ошибки модели не должны ронять сервер
            yield f"data: {json.dumps({'error': str(exc)}, ensure_ascii=False)}\n\n"
            return
        full = "".join(parts)
        with db.connect() as conn:
            conn.execute(
                "INSERT INTO messages (chat_id, role, content) VALUES (?, 'assistant', ?)",
                (chat_id, full),
            )
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/v1/settings")
def get_settings():
    with db.connect() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


@app.put("/api/v1/settings")
def put_settings(body: SettingsUpdate):
    unknown = set(body.values) - ALLOWED_SETTINGS
    if unknown:
        raise HTTPException(400, f"Неизвестные настройки: {', '.join(sorted(unknown))}")
    with db.connect() as conn:
        for k, v in body.values.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (k, v),
            )
    return get_settings()
