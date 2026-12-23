# Local LLM Workbench

A small, reusable FastAPI service for running chat and schema-validated text extraction through an existing Ollama server. Model weights are downloaded separately from Ollama.

## Quick start

Install Python 3.11+ and [Ollama](https://ollama.com/). Start Ollama and pull a model that fits your hardware, for example `ollama pull llama3.2`.

```bash
git clone https://github.com/hirdeshvashishtha/local-llm-workbench.git
cd local-llm-workbench
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
uvicorn workbench.main:app --reload
```

On Windows activate with `.venv\\Scripts\\Activate.ps1`. Open http://127.0.0.1:8000/docs for the interactive API. Use `GET /models` to see installed model names.

## Model and provider links

| Option | Description | Setup |
| --- | --- | --- |
| [Llama 3.2](https://ollama.com/library/llama3.2) | Small local chat and summarization models | `ollama pull llama3.2` |
| [Qwen3 4B](https://ollama.com/library/qwen3:4b) | Local text generation and structured output | `ollama pull qwen3:4b` |
| [OpenAI API](https://platform.openai.com/docs/api-reference/responses) | Hosted chatbot provider, usage may be billed | [API keys](https://platform.openai.com/api-keys) |
| [Groq API](https://console.groq.com/docs/openai) | Hosted chatbot provider with a limited free plan | [Console](https://console.groq.com/) |

See the [model guide](docs/model-guide.md) for model licenses and examples. Hosted providers are supported by the standalone website chatbot.

## Website chatbot

Try the [key-free dummy demo](docs/website-chatbot.md#try-the-dummy-demo-without-a-key) with `CHAT_PROVIDER=demo`. It returns clearly labeled sample replies.

The standalone chatbot supports local Ollama, OpenAI and Groq. It includes an embeddable widget and a demo. See the [complete setup guide](docs/website-chatbot.md) for provider configuration, deployment and website integration.

```bash
uvicorn workbench.website_app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/chatbot after configuring a provider.

## API

- `GET /health` checks the workbench process.
- `GET /models` lists models on the Ollama server.
- `POST /chat` accepts a model, messages and optional temperature.
- `POST /extract` accepts a model and text and returns a summary and tags validated against a schema.

```bash
curl http://127.0.0.1:8000/chat -H 'Content-Type: application/json' -d '{"model":"llama3.2","messages":[{"role":"user","content":"Explain a REST API"}]}'
```

The default Ollama address is `http://127.0.0.1:11434`. Set `OLLAMA_URL` and optionally `OLLAMA_TIMEOUT` in seconds in the process environment to change it.

## Docker

```bash
docker build -t local-llm-workbench .
docker run --rm -p 127.0.0.1:8000:8000 -e OLLAMA_URL=http://host.docker.internal:11434 local-llm-workbench
```

The container must be able to reach Ollama. On Linux, add `--add-host=host.docker.internal:host-gateway` if needed and configure the host listener and firewall for the container network.

## Tests and security

Run `pytest -q`. Tests mock Ollama and need no model download. The API has no authentication and is intended for trusted local use. Add authentication, rate limits and network controls before exposing it. Treat model output as untrusted and review it before use. Check each model's license and hardware requirements.

## License

MIT. See [LICENSE](LICENSE).
