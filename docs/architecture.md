# Architecture

![Volt component diagram](architecture.svg)

```mermaid
flowchart LR
  Founder --> Web[SvelteKit ledger]
  Web --> API[FastAPI same-origin API]
  API --> Engine[Audit, comparison and briefing]
  Engine --> Triggers[Typed triggers: value × confidence × urgency]
  Triggers --> Brief[Interruptions within weekly budget, Monday brief]
  API --> DB[(Postgres workspace and jobs)]
  API --> Local[Optional loopback Ollama]
  Worker --> DB
  Vendors[Publisher pages] --> Refresh[Catalogue CLI]
  Refresh --> Free[Optional free model gateway]
  Refresh --> Review[Source review]
  Review --> Catalogue[Public JSON, CSV and MCP]
  Catalogue --> Engine
```

```mermaid
sequenceDiagram
  actor Founder
  participant Web
  participant API
  participant Engine
  participant State
  Founder->>Web: Upload card CSV
  Web->>API: Stream bounded file body
  API->>Engine: Parse rows and suggest mappings
  Engine-->>Web: Evidence-linked spend and findings
  Founder->>Web: Confirm mappings and workflow estimates
  Web->>State: Save founder-confirmed assumptions via API
  Founder->>Web: Record a gut call
  Web->>Engine: Reveal five options with evidence
  Founder->>Web: Compare or record decision
  Web->>API: Submit typed decision against confirmed options
  API->>State: Append decision and update briefing preference
```

The Python engine uses Decimal for rankings. The browser runs the same formula for immediate what-if interaction. The mutation endpoint validates against the confirmed step. Postgres serialises updates using a row lock. Stored data is scoped to an opaque session cookie and expires after inactivity. The worker reclaims leased jobs and retries retention work. Public market text is processed in a separate CLI. Model-selected sentences are restricted to a list of claims calculated from the card.

`qm/triggers.py` turns the audit, cards, calendar, usage, decisions and dated market events into typed triggers: decision, flip reached, plan limit, renewal within 14 days, launch, price change, risk, stage change, waste and time creep, plus outcome checks. Each trigger's score is expected monthly value × confidence × urgency, and it carries that arithmetic for the interface. Triggers scoring 10 or more interrupt, capped by the founder's weekly budget; the rest go to the Monday brief and the email digest. A rejection with a reason suppresses the card's decision and launch triggers until its flip condition is reached.
