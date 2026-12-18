# Architecture

![Quartermaster component diagram](architecture.svg)

```mermaid
flowchart LR
  Founder --> Web[SvelteKit ledger]
  Web --> API[FastAPI same-origin API]
  API --> Engine[Audit, comparison and briefing]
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
