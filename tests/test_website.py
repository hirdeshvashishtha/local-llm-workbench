from fastapi.testclient import TestClient

from workbench.website_app import app, create_app
from workbench import website


def test_ollama_chat_and_origin(monkeypatch):
    monkeypatch.setenv("CHAT_PROVIDER", "ollama")
    monkeypatch.setenv("CHAT_ALLOWED_ORIGINS", "https://example.com")
    monkeypatch.setattr(website, "_hits", {})
    calls = []

    async def fake(url, payload, headers=None):
        calls.append((url, payload, headers))
        return {"message": {"content": "Hello"}}

    monkeypatch.setattr(website, "_request_json", fake)
    with TestClient(create_app()) as client:
        body = {"messages": [{"role": "user", "content": "Hi"}]}
        assert client.get("/chatbot").status_code == 200
        assert client.get("/widget.js").status_code == 200
        assert client.post("/website-chat", json=body, headers={"Origin": "https://evil.example"}).status_code == 403
        result = client.post("/website-chat", json=body, headers={"Origin": "https://example.com"})
        assert result.json()["message"] == "Hello"
        assert result.headers["access-control-allow-origin"] == "https://example.com"
    assert calls[0][0].endswith("/api/chat")
    assert calls[0][1]["stream"] is False


def test_hosted_providers(monkeypatch):
    monkeypatch.setenv("CHAT_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(website, "_hits", {})
    calls = []

    async def fake(url, payload, headers=None):
        calls.append((url, payload, headers))
        if "openai.com" in url:
            return {"output": [{"type": "message", "content": [{"type": "output_text", "text": "OpenAI reply"}]}]}
        return {"choices": [{"message": {"content": "Groq reply"}}]}

    monkeypatch.setattr(website, "_request_json", fake)
    with TestClient(app) as client:
        body = {"messages": [{"role": "user", "content": "Hi"}]}
        monkeypatch.setenv("CHAT_PROVIDER", "openai")
        assert client.post("/website-chat", json=body).json()["message"] == "OpenAI reply"
        monkeypatch.setenv("CHAT_PROVIDER", "groq")
        assert client.post("/website-chat", json=body).json()["message"] == "Groq reply"
    assert calls[0][2]["Authorization"] == "Bearer test-key"
    assert calls[1][0].endswith("/chat/completions")


def test_rate_limit(monkeypatch):
    monkeypatch.setenv("CHAT_REQUESTS_PER_MINUTE", "1")
    monkeypatch.setattr(website, "_hits", {})

    async def fake(messages):
        return "Hello"

    monkeypatch.setattr(website, "provider_reply", fake)
    with TestClient(app) as client:
        body = {"messages": [{"role": "user", "content": "Hi"}]}
        assert client.post("/website-chat", json=body).status_code == 200
        assert client.post("/website-chat", json=body).status_code == 429


def test_demo_without_provider(monkeypatch):
    monkeypatch.setenv("CHAT_PROVIDER", "demo")
    monkeypatch.setattr(website, "_hits", {})
    with TestClient(create_app()) as client:
        reply = client.post("/website-chat", json={"messages": [{"role": "user", "content": "hello"}]})
        assert reply.status_code == 200
        assert reply.json()["message"].startswith("Demo reply:")
