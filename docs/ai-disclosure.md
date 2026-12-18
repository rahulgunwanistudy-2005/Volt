# AI disclosure

Reviewed 2026-12-18. Volt’s stock fictional audit, comparison, triggers and briefing use code, at zero hosted model calls and zero hosted model tokens. The optional model explainer receives a set of verified claims and can select only their identifiers. A rejected selection falls back to a deterministic explanation.

| Provider and model | Role | Access | Verified execution |
| --- | --- | --- | --- |
| Local Ollama, Qwen2.5 3B | Select and order supported claims | Downloadable weights, local inference | Fictional deck case: one call, 294 input tokens, 26 output tokens, 6,588 ms. Repeat served from the process cache. |
| Groq, GPT-OSS 120B | Propose structured facts from public catalogue pages | Groq Free: 100 requests a day, 8,000 tokens a minute (headers, 2026-12-19) | See the catalogue refresh numbers below |
| Groq, Qwen 3.8 27B | Second Groq fallback with its own limits | Groq Free, same limits, separate bucket | See below |
| OpenRouter, Gemma 4 31B Free | Last fallback for public catalogue evidence | `:free` open-weight model, no credits purchased | See below |

**Measured catalogue refresh (2026-12-18 UTC).** One pass over all 68 tools read 63 pricing pages; five could not be fetched or were too large and stay “price unverified”. The gateway made 75 hosted attempts using 152,305 tokens: GPT-OSS 120B on Groq 35 attempts (23 valid, 75,344 tokens), Qwen 3.8 27B on Groq 31 attempts (28 valid, 76,961 tokens), Gemma 4 31B on OpenRouter 9 attempts (all rate-limited). That is 1.1 attempts per tool. The models proposed 206 facts; review accepted 68 and rejected 137 with logged reasons. [Call summary](../evals/reports/hosted-calls.json)

**Per card and per weekly run:** zero model calls. Cards, triggers, the Monday brief and the digest are computed in code.

Model responses are validated using Pydantic. Hosted providers are blocked from business evidence. All configured models operate without tools and log model name, tokens when available, latency, status and cache events. The public fact pipeline also verifies the quote against fetched text and requires review before publication. See [free-stack verification](adr/0001-free-stack.md) and the [Ollama model card](https://ollama.com/library/qwen2.5:3b).

Typed judgments take five local samples and report the vote share, then map it through an isotonic calibration fitted on a labelled development set. The E6 run used Qwen2.5 3B on Ollama: 200 questions, 1,000 local calls, 427 seconds, zero hosted calls. Held-out accuracy was 56%, and the model gave a unanimous answer on 98 of 105 held-out questions, so raw vote shares overstate confidence. Expected calibration error fell from 0.423 to 0.055 after calibration. Volt therefore answers from a cited fact whenever one exists. No confidence percentages are shown for deterministic estimates. [Calibration data](../evals/reports/calibration.json)

Construction used OpenAI Codex with GPT-6 and web search, then Claude Code with Claude Opus 5.5. Local verification used Python, pytest, Ruff, mypy, TypeScript, Svelte, Vite, Vitest, ESLint and Playwright. See the [building log](ai-assisted-building.md).

The Market search also uses BAAI BGE-small-en-v1.5 embeddings (MIT, local CPU via FastEmbed and ONNX Runtime). It encodes the public catalogue once per process and performs one local embedding call per search. It falls back to BM25 if weights are unavailable. This path does not send queries to Hugging Face or any inference provider. Docker downloads the pinned public weight snapshot at build time. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)
