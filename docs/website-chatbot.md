# Website AI chatbot

The standalone `workbench.website_app` service serves a floating chat widget, a demo page and a chat endpoint. It supports Ollama, OpenAI and Groq. It does not expose the workbench's administrative model routes.

## Local setup

From the repository root, create a Python 3.11+ virtual environment and run `pip install -e '.[test]'`. Activate the environment first. Choose one provider below, then start:

```bash
uvicorn workbench.website_app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/chatbot and click Chat. Check /health for process liveness.

## Try the dummy demo without a key

Set the demo provider and start the standalone service. This mode uses fixed sample replies and makes no external AI requests.

```bash
CHAT_PROVIDER=demo uvicorn workbench.website_app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/chatbot and click Chat. Try “hello” or “What is the price?”. On PowerShell set `$env:CHAT_PROVIDER="demo"` before running uvicorn.

```bash
docker build -f Dockerfile.chatbot -t website-chatbot .
docker run --rm -p 127.0.0.1:8000:8000 -e CHAT_PROVIDER=demo website-chatbot
```

## Providers

### Ollama, local inference

Install [Ollama](https://ollama.com/), start its server and run `ollama pull llama3.2`. Set these environment variables before starting the app.

```bash
export CHAT_PROVIDER=ollama
export CHAT_MODEL=llama3.2
export OLLAMA_URL=http://127.0.0.1:11434
```

Local inference has hardware and hosting costs. The model download is separate.

### OpenAI API

Set `CHAT_PROVIDER=openai`, `CHAT_MODEL` to a model available to your account and `OPENAI_API_KEY` to your server-side key. OpenAI API usage may be billed. Set a project budget and usage limits in your provider account.

### Groq API

Set `CHAT_PROVIDER=groq`, `CHAT_MODEL` to a model currently available in your Groq console, and `GROQ_API_KEY` to your server-side key. Groq offers a free plan with limits subject to change. Check [current limits](https://console.groq.com/docs/rate-limits) and model availability.

In PowerShell use `$env:CHAT_PROVIDER="groq"` and similar assignments. Set keys in the hosting secret manager or your local environment. Never commit keys or put them in website JavaScript.

## Embed on a website

Deploy the standalone service behind HTTPS. Set `CHAT_ALLOWED_ORIGINS` to the exact comma-separated website origins, for example `https://www.example.com,https://example.com`. Restart after changing it. Add this before the closing body tag of your site, replacing the service URL:

```html
<script src="https://chat.example.com/widget.js" data-title="Support assistant" defer></script>
```

The widget sends messages to `POST /website-chat` on the script's origin. It keeps the last few turns in page memory. A site's Content Security Policy must allow the script origin, its connection origin and the widget's inline style. Use `CHAT_SYSTEM_PROMPT` to set the assistant's purpose. The service has no access to your website content unless you explicitly include it in the prompt.

## Deployment and safety

```bash
docker build -t website-chatbot .
docker run --rm -p 127.0.0.1:8000:8000 --env-file /path/to/private/chat.env website-chatbot uvicorn workbench.website_app:app --host 0.0.0.0 --port 8000
```

Supply provider configuration through the private environment file. For Ollama in a separate container or host, configure a reachable protected address. For public deployment put the service behind TLS and a gateway with authentication or abuse protection, request size limits, shared rate limits and spending controls. The built-in per-IP limiter is in memory and per process, and CORS alone does not authenticate callers. Configure trusted proxy handling at the gateway. Avoid logging conversations. Obtain consent before sending personal data to a hosted provider and review that provider's retention terms. Treat generated content as untrusted.

## Verify

Run `pytest -q` for mocked provider and origin tests. Test the demo with your configured provider, then load the widget from an allowed website origin. Check that a disallowed origin is rejected and no API keys appear in browser developer tools.

Official references: [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses), [Groq compatibility](https://console.groq.com/docs/openai), [Ollama API](https://docs.ollama.com/api).

## Deploy the chatbot container

Build with `docker build -f Dockerfile.chatbot -t website-chatbot .`. On a Docker hosting service, select `Dockerfile.chatbot` as the Dockerfile path, configure the provider variables in the secret manager, and enable HTTPS. Set `CHAT_ALLOWED_ORIGINS` to your website origin and, if needed, the chatbot service's own HTTPS origin. The container respects the hosting platform's `PORT` variable. Hosted inference and hosting may incur charges.
