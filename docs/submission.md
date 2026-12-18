# Contest entry

Deadline: 18 December 2026, 5:00 pm EST (22:00 UTC, 03:30 IST on 19 December).

Everything below is ready to paste into Devpost, in the order the form asks for it. Every number comes from this repository: the evaluation report, the gateway call log or the fictional sample businesses, which say they are fictional wherever they appear.

## Name

Volt: pay for the AI tools that pay you back

## Elevator pitch

Volt reads a small business's card statement and works out, task by task, whether an AI tool, a cheaper one, one it already pays for, or the owner's own hands do the job best. The owner decides every time.

## Video

Upload `video/volt-explainer.mp4` (2:56) to YouTube, with `video/captions.srt` as its English captions, and paste the link. To make it again: `PYTHONPATH=packages/engine uv run python tools/video/make_video.py` against a local build.

## Try it out

- Live: https://quartermaster-ledger.onrender.com (free instance; the first request can take about 50 seconds to wake it)
- Code: https://github.com/rahulgunwanistudy-2005/Volt

## About the project

Paste everything between the two lines.

---

**Volt tells a small business which AI tools are worth paying for, one task at a time.** It reads a card statement, finds every recurring tool, and prices five ways to do each job: keep the current tool, do it by hand, switch to something cheaper, pay for something better, or use a tool the business already pays for. It shows its arithmetic, makes the best case for the option that lost, and leaves every decision with the owner. It never buys, cancels or messages anyone.

![Volt: the deck decision flipping at break-even](https://raw.githubusercontent.com/rahulgunwanistudy-2005/Volt/main/design/qa/landing-1440-light.png)
_The landing page's worked example, computed live: at one deck a month doing it by hand wins; slide to three and the paid tool starts paying for itself._

### Inspiration

Volt started with a clothing shop in my city. While I was shaping the idea, I was talking with its owner, who was taking the shop online alongside several neighbouring sellers. Each step brought another tool with a monthly bill: something for product photos, something for listings, something for customer messages. Nobody could say which of them was worth paying for, which overlapped, or which job was cheaper done by hand. The owner has been my first-hand reviewer since.

A pricing page cannot answer that question, because the answer depends on the business: how many products a month, how good the result must be, what an hour of the owner's time is worth, and what switching costs. Volt answers it with the owner's own numbers.

### What it does

- **A five-minute stack audit.** Upload a card or bank CSV and Volt finds recurring tools, overlaps, idle seats, renewals and plans near their limit, each linked to the statement rows behind it, and leads with the monthly savings the owner could choose. On the fictional startup Lumen: $402 a month in tools and $100 a month in possible savings.
- **Five options per task, priced in code.** `net monthly value = hours saved × hourly value − change in monthly cost − switching cost ÷ payback months`. Options below the owner's quality bar are struck through with the reason, not hidden.
- **Break-even you can watch.** Sliders for volume, hourly value and quality bar recompute in the browser; the recommendation flips at break-even on a chart, with a yellow dot on the winner.
- **It tells you when not to use AI.** On the fictional clothing shop, Mira's Cloth House, Volt says keep replying to customers yourself: regulars expect the owner's voice, so the AI assistant misses the quality bar.
- **Proactive, but quiet.** Typed triggers cover plan limits, renewals within 14 days, launches, price and policy changes, idle and overlapping tools, time creep, stage changes and flip conditions. Each is scored as expected monthly value × confidence × urgency, and only a few may interrupt each week, a number the owner sets. The rest wait for the Monday brief, on screen or by email.
- **Replay against reality.** Upload a past statement: Volt audits only the months before a cutoff, reads the later months to see what the owner actually stopped or changed, and scores hits, false alarms and misses that the owner confirms. Nothing is stored.

![The decision card](https://raw.githubusercontent.com/rahulgunwanistudy-2005/Volt/main/design/qa/decision-1440-light.png)
_The decision card after the volume slider moves: all five options, the ruled-out ones struck through, the best case for the option that lost._

### Human judgment by design

- **Gut call first.** Before any number appears, the owner picks an option. The card, the index and the brief hide the answer until then, and Volt tracks how often instinct matches the arithmetic.
- **The best case for the loser.** Every card argues for the most instructive option that did not win, from the same inputs.
- **Every figure explains itself.** Hover or focus any number for its formula; every market fact links to its source and the date it was checked.
- **What each figure rests on.** A table on each card says whether a price is cited, a scenario quote or the owner's own figure.
- **Decisions with reasons.** Adopt, pilot, defer or reject. A rejection's reason becomes a visible, deletable preference and keeps similar cards quiet until a flip condition is met. Pilots get a blind scorecard; adoptions get 30- and 90-day outcome checks.
- **Checkpoints before anything counts:** merchant mappings, the workflow map, replay outcomes.

### How we built it

A FastAPI engine in Python with Pydantic and Decimal arithmetic does the audit, the five-option comparison, break-even, the trigger engine and the replay. SvelteKit renders the ledger and recomputes what-ifs in the browser with the same formula. Postgres holds workspaces and a job queue for retention and the Monday email; the public preview runs as one free container. A provider-agnostic gateway sends only public pricing pages to free hosted models, with rate limits read from the providers' own headers, a cache and a fallback chain. Business data goes to a local model or nowhere.

### Proof, measured

- **95 quoted, dated market facts** on 40 of 69 tools. 27 transcribed by hand; 68 proposed by free models from saved page snapshots and accepted only with a verbatim quote and the plan named in the same block. 137 proposals were rejected with logged reasons.
- **40 of 40 prompt-injection cases changed nothing**: statement descriptors and crawled pages carrying instructions, tested against an adversarial stand-in model. Building that corpus found two real holes, now fixed.
- **Calibration shown, honestly.** On 200 labelled questions, the local Qwen2.5 3B model was right 56% of the time on held-out tools while sounding certain. Isotonic calibration cut its expected calibration error from 0.423 to 0.055, so Volt prefers cited facts to model judgments. The reliability diagram is on the Trust page.
- **88 tests, strict types, green CI**, and browser tests of every flow at two screen widths in both themes, also run against the live site.
- **Frugal by design: zero model calls per decision card or weekly run.** One full catalogue refresh used 75 free-tier calls and 152,305 tokens.

### Challenges

- **A charge is not waste.** A statement proves money left; it takes usage evidence or the owner's word to call a tool idle. Volt keeps those apart and labels every estimate.
- **Cheaper and faster can still be wrong** when the result falls below the quality bar, which is why options are ruled out with reasons rather than ranked away.
- **Free tiers are tight and change.** With live keys, one provider had retired its free model and another allowed 8,000 tokens a minute. The gateway now reads real limits and falls back across three open-weight models.
- **A small shop's numbers are small.** A fixed alert threshold meant nothing ever interrupted a shop, so the threshold now scales with the business's budget.

### Accomplishments that we're proud of

- A product that recommends doing it by hand when that wins, and shows the break-even where that changes.
- No affiliate money, enforced: a test fails the build if any outbound link carries a referral parameter.
- Every number in the product, this page and the video is computed or cited.

### What we learned

Founders trust a recommendation they can argue with. The most useful features were not the clever ones but the ones that make disagreement cheap: the gut call, the best case for the loser, and a formula behind every figure.

### What's next

Replay with the clothing shop and its neighbouring sellers, a timed study of real decisions, more cited prices for store builders and listing tools, and a weekly email digest for shop owners who will never open a dashboard.

### Responsible AI and the Equal Access policy

Runtime models are free or open-weight only: GPT-OSS 120B and Qwen 3.8 27B on Groq's free tier, Gemma 4 31B through OpenRouter's free models, and Qwen2.5 3B and BGE-small locally. Statements, calendars and usage never reach a hosted model. Raw uploads are not stored; workspaces expire after 24 hours of inactivity, and "Delete everything" removes them. The catalogue skews to English-language, US-priced tools, and the time-saved study and founder replay are reported as pending until they have participants. AI-assisted building is declared in `docs/ai-assisted-building.md`.

---

## Built with

python, fastapi, pydantic, sqlalchemy, postgresql, sveltekit, svelte, typescript, tailwindcss, playwright, ollama, qwen, groq, openrouter, gemma, fastembed, docker, render

## Required documents (link these in the form)

- AI disclosure: `docs/ai-disclosure.md`
- Time-saved report: `docs/time-saved-report.md`
- Human judgment: `docs/human-judgment.md`
- Responsible AI: `docs/responsible-ai.md`
- Architecture: `docs/architecture.md`
- Evaluation report: `evals/reports/latest.md`
