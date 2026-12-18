# ADR 0001 · Free stack

Reviewed December 18, 2026. Use Groq and OpenRouter only for public catalogue evidence. Model-free audit and demonstration paths remain usable during outages. Private records stay in the decision engine.

- Groq lists GPT-OSS 120B on Free, with separate request and token caps. Rate limits can vary by account. [Groq](https://console.groq.com/docs/rate-limits)
- OpenRouter lists GPT-OSS 120B Free. The no-purchase tier permits 20 requests per minute and 50 per day. [Model](https://openrouter.ai/openai/gpt-oss-120b%3Afree) · [Limits](https://openrouter.ai/docs/api_reference/limits)
- Workers AI Free includes 10,000 neurons per day. TypeSafe Jev is a third-party Gateway model with token pricing. Use neither for this release. [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) · [Jev](https://developers.cloudflare.com/ai/models/typesafe/jev/)
- Cloudflare Pages Free lists 500 builds per month. Prefer same-origin Compose and Caddy when an Always Free VM is available. Oracle VM eligibility and capacity depend on the account and home region. [Pages](https://developers.cloudflare.com/pages/platform/limits/) · [Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm)
- Neon Free lists 100 CU-hours and 1 GB per project. The quickstart uses Compose Postgres and can use a managed DSN. [Neon](https://neon.com/pricing)
- Resend Free lists 100 sends per day. Enabling it requires sender and recipient verification. [Resend](https://resend.com/pricing)
- Cerebras describes a one-time expiring promotional credit that needs a payment method. Gemini Free lists product-improvement usage for eligible free text services. Keep both outside this implementation. [Cerebras](https://www.cerebras.ai/pricing) · [Google](https://ai.google.dev/gemini-api/docs/pricing)
- The preview uses BGE-small-en-v1.5 on CPU for catalogue ranking, with the quantised ONNX snapshot pinned by revision. No API key or paid model is required. [Supported FastEmbed models](https://qdrant.github.io/fastembed/examples/Supported_Models/)

## Update, December 19, 2026

Checked with live free keys, no credits purchased:

- Groq response headers report 100 requests a day and 8,000 tokens a minute for each of `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`. One catalogue extraction uses about 3,400 tokens, so the gateway allows two calls a minute per model and treats them as separate fallbacks.
- OpenRouter no longer serves `openai/gpt-oss-120b:free` (HTTP 404). The fallback is `google/gemma-4-31b-it:free`, an open-weight model. It returned HTTP 429 during the check, so it is the last fallback.
- All three remain public-text only. Statements, calendars and usage never reach them.
