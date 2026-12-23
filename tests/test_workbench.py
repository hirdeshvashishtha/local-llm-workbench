import json

import httpx
from fastapi.testclient import TestClient

from workbench.main import app, ollama_client


def test_workbench():
    def handler(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "demo"}]})
        payload = json.loads(request.content)
        assert payload["stream"] is False
        content = '{"summary":"Example","tags":["demo"]}' if "format" in payload else "Hello"
        return httpx.Response(200, json={"model": "demo", "message": {"content": content}})

    async def fake_client():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://test") as client:
            yield client

    app.dependency_overrides[ollama_client] = fake_client
    try:
        with TestClient(app) as client:
            assert client.get("/health").json()["status"] == "ok"
            assert client.get("/models").json()["models"][0]["name"] == "demo"
            assert client.post("/chat", json={"model": "demo", "messages": [{"role": "user", "content": "Hi"}]}).json()["message"] == "Hello"
            assert client.post("/extract", json={"model": "demo", "text": "Example"}).json()["tags"] == ["demo"]
            assert client.post("/chat", json={"model": "demo", "messages": []}).status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_upstream_failure():
    async def fake_client():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(503)), base_url="http://test") as client:
            yield client

    app.dependency_overrides[ollama_client] = fake_client
    try:
        with TestClient(app) as client:
            assert client.get("/models").status_code == 502
    finally:
        app.dependency_overrides.clear()
