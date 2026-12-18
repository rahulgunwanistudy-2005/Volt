# ADR 0003 · Rename the product to Volt

Date: 2026-12-19

The product is now called Volt. Every user-facing surface uses the new name: the web app, the Monday brief email, the MCP server, the catalogue export, the documents and the study materials.

These names are unchanged on purpose:

- The Python package stays `qm` and environment variables keep the `QM_` prefix. Renaming them would break the running deployment and every local `.env` for no change in behaviour.
- The live preview stays at `quartermaster-ledger.onrender.com` until the Render service is renamed.
- The GitHub repository stays at `rahulgunwanistudy-2005/QuarterMaster` until its owner renames it. GitHub redirects the old URL after a rename.

The local Compose database user, password and name changed from `quartermaster` to `volt`. Run `docker compose down -v` once to recreate the local volume.
