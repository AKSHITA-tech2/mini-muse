"""The web server. Start it with: uvicorn main:app"""
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from ollama import ResponseError
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from agent import Muse
from guards import hide_secrets
from store import Store

HERE = Path(__file__).parent

app = FastAPI(title="Mini Muse")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

store = Store(HERE / "minimuse.db")
muse = Muse(store)


class Name(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class Decision(BaseModel):
    id: str
    allow: bool


class Memory(BaseModel):
    text: str = Field(min_length=1, max_length=300)


@app.exception_handler(ConnectionError)
@app.exception_handler(httpx.TransportError)
def ollama_is_off(request, error):
    return JSONResponse({"detail": "Can't reach Ollama. Open the Ollama app, then try again."}, 503)


@app.exception_handler(ResponseError)
def ollama_said_no(request, error):
    return JSONResponse({"detail": f"Ollama said: {error.error}"}, 503)


@app.get("/")
def page():
    return FileResponse(HERE / "frontend" / "index.html")


@app.get("/state")
def state():
    return {"name": store.name(), "memories": store.memories(), "tasks": store.tasks(),
            "messages": store.messages(50), "deletions": store.deletions()}


@app.post("/name")
def save_name(body: Name):
    store.set_name(body.name.strip())
    return {"ok": True}


@app.post("/chat")
def chat(body: Message):
    return muse.chat(body.message)


@app.post("/decide")
def decide(body: Decision):
    return muse.decide(body.id, body.allow)


@app.put("/memories/{memory_id}")
def correct(memory_id: int, body: Memory):
    if not store.memory(memory_id):
        raise HTTPException(404, "That memory is already gone.")
    store.correct(memory_id, hide_secrets(body.text))
    return {"ok": True}


@app.delete("/memories/{memory_id}")
def forget(memory_id: int):
    if not store.memory(memory_id):
        raise HTTPException(404, "That memory is already gone.")
    return {"similar": muse.forget(memory_id)}


app.mount("/frontend", StaticFiles(directory=HERE / "frontend"))
