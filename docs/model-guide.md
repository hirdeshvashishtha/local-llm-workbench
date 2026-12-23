# Model guide

The workbench calls an Ollama server. Download model weights using Ollama, subject to the model's license and your hardware capacity.

| Model | Suggested use | Source |
| --- | --- | --- |
| Qwen3 4B | Chat, summaries and structured extraction | [Ollama](https://ollama.com/library/qwen3:4b), [model card](https://huggingface.co/Qwen/Qwen3-4B) |
| Llama 3.2 | Lightweight chat and summaries | [Ollama](https://ollama.com/library/llama3.2) |

Qwen3 4B is listed under Apache 2.0. Llama 3.2 has its own community license. Review the linked terms before use. Memory requirements vary with quantization and context size.

```bash
ollama pull qwen3:4b
ollama list
```

Start the workbench as described in the README. In /docs, call POST /chat with:

```json
{"model":"qwen3:4b","messages":[{"role":"user","content":"Summarize the benefits of automated testing."}]}
```

Use POST /extract for schema-validated summaries and tags. Model quality varies, and generated output should be reviewed. Automated tests mock Ollama; they do not benchmark or validate model quality. Embedding models are outside the current chat API.
