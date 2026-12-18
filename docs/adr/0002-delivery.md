# ADR 0002 · Local judging path and staged extraction

The locally available Ghosted toolchain uses SvelteKit 3 and Svelte 5. Reuse those installed versions and the Editorial design reference. Keep Tailwind and client-side what-if arithmetic. The original stack specified SvelteKit 2.

Use an in-memory session repository for dependency-free judging and Postgres in Compose. The first migration holds an isolated workspace aggregate in JSONB; individual tables will be useful once analysis joins and update patterns need them. A rolling 24-hour inactivity limit reduces the surface area of the no-account workflow.

The audit and demo run deterministically. The two credentialed free providers are available to the catalogue CLI for public page excerpts. Quote checks and a human review step keep newly extracted facts out of the checked-in catalogue until verified. Current fixtures explicitly distinguish synthetic contract amounts from vendor facts.
