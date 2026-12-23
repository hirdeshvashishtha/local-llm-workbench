import json
import os
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError

app = FastAPI(title="Local LLM Workbench", version="0.1.0")


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=32000)


class ChatRequest(BaseModel):
    model: str = Field(min_length=1, max_length=120)
    messages: list[Message] = Field(min_length=1, max_length=40)
    temperature: float = Field(default=0.2, ge=0, le=2)


class ExtractRequest(BaseModel):
    model: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=1, max_length=32000)


class Extraction(BaseModel):
    summary: str
    tags: list[str]


async def ollama_client():
    # The operator chooses the server. Requests cannot override its address.
    async with httpx.AsyncClient(
        base_url=os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"),
        timeout=float(os.getenv("OLLAMA_TIMEOUT", "120")),
        trust_env=False,
    ) as client:
        yield client


async def call_ollama(client: httpx.AsyncClient, method: str, path: str, **kwargs):
    try:
        response = await client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Ollama request failed. Check the server and model.") from exc


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/models")
async def models(client=Depends(ollama_client)):
    return await call_ollama(client, "GET", "/api/tags")


@app.post("/chat")
async def chat(body: ChatRequest, client=Depends(ollama_client)):
    result = await call_ollama(client, "POST", "/api/chat", json={
        "model": body.model, "messages": [m.model_dump() for m in body.messages],
        "stream": False, "options": {"temperature": body.temperature},
    })
    try:
        return {"model": result["model"], "message": result["message"]["content"]}
    except (KeyError, TypeError) as exc:
        raise HTTPException(502, "Unexpected Ollama response") from exc


@app.post("/extract", response_model=Extraction)
async def extract(body: ExtractRequest, client=Depends(ollama_client)):
    result = await call_ollama(client, "POST", "/api/chat", json={
        "model": body.model,
        "messages": [{"role": "system", "content": "Summarize the supplied text and return a summary and tags as JSON."},
                     {"role": "user", "content": body.text}],
        "format": Extraction.model_json_schema(), "stream": False,
        "options": {"temperature": 0},
    })
    try:
        return Extraction.model_validate_json(result["message"]["content"])
    except (KeyError, TypeError, ValidationError, ValueError) as exc:
        raise HTTPException(502, "Model returned invalid structured output") from exc
