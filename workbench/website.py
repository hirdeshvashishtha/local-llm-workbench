"""Embeddable website chat. Provider credentials stay on the server."""
import os
import threading
import time
from collections import deque
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal

router = APIRouter()
STATIC = Path(__file__).parent / "website_static"
_hits = {}
_lock = threading.Lock()


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class WebsiteChat(BaseModel):
    messages: list[Turn] = Field(min_length=1, max_length=6)


def allowed_origins():
    return [s.strip().rstrip("/") for s in os.getenv("CHAT_ALLOWED_ORIGINS", "").split(",") if s.strip()]


def limit_request(ip):
    # Per-process limit. Use a shared gateway limiter for public deployments.
    now = time.monotonic()
    with _lock:
        for key in list(_hits):
            q = _hits[key]
            while q and now - q[0] >= 60:
                q.popleft()
            if not q:
                del _hits[key]
        if ip not in _hits and len(_hits) >= 4096:
            raise HTTPException(429, "Too many requests")
        q = _hits.setdefault(ip, deque())
        if len(q) >= int(os.getenv("CHAT_REQUESTS_PER_MINUTE", "20")):
            raise HTTPException(429, "Too many requests")
        q.append(now)


async def _request_json(url, payload, headers=None):
    try:
        async with httpx.AsyncClient(timeout=90, trust_env=False) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, "Chat provider request failed") from exc


async def provider_reply(messages):
    provider = os.getenv("CHAT_PROVIDER", "ollama").lower()
    if provider == "demo":
        text = messages[-1].content.casefold()
        if "price" in text or "cost" in text:
            return "Demo reply: plans would be listed on the pricing page."
        if "hello" in text or "hi" == text.strip():
            return "Demo reply: hello! Ask about pricing or support."
        return "Demo reply: this is a simulated chatbot. Connect a provider for live AI responses."
    model = os.getenv("CHAT_MODEL", "llama3.2" if provider == "ollama" else "")
    instruction = os.getenv("CHAT_SYSTEM_PROMPT", "You are a helpful website assistant. Be concise. Say when you do not know.")
    turns = [m.model_dump() for m in messages]
    if not model:
        raise HTTPException(503, "Set CHAT_MODEL on the server")
    if provider == "ollama":
        base = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        result = await _request_json(base + "/api/chat", {
            "model": model, "stream": False, "options": {"num_predict": 500},
            "messages": [{"role": "system", "content": instruction}] + turns,
        })
        try:
            return result["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise HTTPException(502, "Invalid provider response") from exc
    if provider not in ("openai", "groq"):
        raise HTTPException(503, "Unsupported CHAT_PROVIDER")
    key = os.getenv("OPENAI_API_KEY" if provider == "openai" else "GROQ_API_KEY")
    if not key:
        raise HTTPException(503, "Provider API key is not configured")
    headers = {"Authorization": "Bearer " + key}
    if provider == "openai":
        result = await _request_json("https://api.openai.com/v1/responses", {
            "model": model, "instructions": instruction, "input": turns,
            "max_output_tokens": 500, "store": False,
        }, headers)
        try:
            return "\n".join(part["text"] for item in result["output"]
                             if item.get("type") == "message"
                             for part in item.get("content", []) if part.get("type") == "output_text")
        except (KeyError, TypeError, AttributeError) as exc:
            raise HTTPException(502, "Invalid provider response") from exc
    result = await _request_json("https://api.groq.com/openai/v1/chat/completions", {
        "model": model, "messages": [{"role": "system", "content": instruction}] + turns,
        "max_tokens": 500,
    }, headers)
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(502, "Invalid provider response") from exc


@router.post("/website-chat")
async def website_chat(body: WebsiteChat, request: Request):
    origin = request.headers.get("origin")
    own_origin = str(request.base_url).rstrip("/")
    if origin and origin.rstrip("/") not in [own_origin, *allowed_origins()]:
        raise HTTPException(403, "Origin not allowed")
    if body.messages[-1].role != "user":
        raise HTTPException(422, "Last message must be from the user")
    limit_request(request.client.host if request.client else "unknown")
    reply = await provider_reply(body.messages)
    if not isinstance(reply, str) or not reply.strip():
        raise HTTPException(502, "Provider returned no text")
    return {"message": reply}


@router.get("/widget.js", include_in_schema=False)
def widget():
    return FileResponse(STATIC / "widget.js", media_type="application/javascript")


@router.get("/chatbot", include_in_schema=False)
def demo():
    return FileResponse(STATIC / "demo.html", media_type="text/html")
