# AI disclosure

Reviewed 2026-12-18. Quartermaster’s stock fictional audit, comparison, triggers and briefing use code, at zero hosted model calls and zero hosted model tokens. The optional model explainer receives a set of verified claims and can select only their identifiers. A rejected selection falls back to a deterministic explanation.

| Provider and model | Role | Access | Verified execution |
| --- | --- | --- | --- |
| Local Ollama, Qwen2.5 3B | Select and order supported claims | Downloadable weights, local inference | Fictional deck case: one call, 294 input tokens, 26 output tokens, 6,588 ms. Repeat served from the process cache. |
| Groq, GPT-OSS 120B | Propose structured facts from public catalogue pages | Groq Free, app request caps below documented free allowance | Live credentials pending |
| OpenRouter, GPT-OSS 120B Free | Ordered fallback for public catalogue evidence | `:free` model; 20 RPM and 50 requests per day without buying credits | Live credentials pending |

Model responses are validated using Pydantic. Hosted providers are blocked from business evidence. All configured models operate without tools and log model name, tokens when available, latency, status and cache events. The public fact pipeline also verifies the quote against fetched text and requires review before publication. See [free-stack verification](adr/0001-free-stack.md) and the [Ollama model card](https://ollama.com/library/qwen2.5:3b).

Typed judgment support returns a vote share when a majority answers with an allowed label. Calibrated confidence and evaluation metrics require a labelled holdout set. No confidence percentages are shown for deterministic estimates.

Construction used OpenAI Codex with GPT-6 and web search. Local verification used Python, pytest, Ruff, mypy, TypeScript, Svelte, Vite, Vitest, ESLint and Playwright. See the [building log](ai-assisted-building.md).

The Market search also uses BAAI BGE-small-en-v1.5 embeddings (MIT, local CPU via FastEmbed and ONNX Runtime). It encodes the public catalogue once per process and performs one local embedding call per search. It falls back to BM25 if weights are unavailable. This path does not send queries to Hugging Face or any inference provider. Docker downloads the pinned public weight snapshot at build time. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)
