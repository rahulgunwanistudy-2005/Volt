"""Opt-in founder digest for one operator-configured, verified recipient."""

import os
import re
from dataclasses import dataclass
from datetime import date

import httpx
from qm.workspace import Workspace, view

from services.api.store import Store


@dataclass(frozen=True)
class DigestSettings:
    recipient: str
    sender: str
    secret: str
    workspace: str

    @classmethod
    def configured(cls) -> "DigestSettings | None":
        recipient = os.getenv("DIGEST_TO", "")
        sender = os.getenv("DIGEST_FROM", "")
        secret = os.getenv("RESEND_API_KEY", "")
        workspace = os.getenv("DIGEST_WORKSPACE_KEY", "")
        if not (sender and recipient and secret and re.fullmatch(r"[0-9a-f]{64}", workspace)):
            return None
        return cls(recipient, sender, secret, workspace)


def render(workspace: Workspace, today: date) -> str:
    snapshot = view(workspace, today)
    lines = [f"Volt Monday brief for {snapshot.profile.name}", f"Prepared for {today.isoformat()}.", ""]
    if snapshot.interrupts:
        lines.append("Needs you this week")
        lines += [f"- [{s.kind}] {s.title}. {s.detail} ({s.why})" for s in snapshot.interrupts]
        lines.append("")
    if snapshot.brief:
        lines.append("Also this week")
        lines += [f"- [{s.kind}] {s.title}. {s.detail}" for s in snapshot.brief]
        lines.append("")
    lines.append("Volt never buys, cancels or messages anyone for you. Every decision is yours.")
    if not (snapshot.interrupts or snapshot.brief):
        lines.insert(3, "Nothing needs your attention this week.")
    return "\n".join(lines)


async def deliver(store: Store, settings: DigestSettings, key: str, today: date) -> None:
    workspace = await store.read(settings.workspace)
    if workspace is None or workspace.sample:
        return
    async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.secret}", "Idempotency-Key": key},
            json={"from": settings.sender, "to": [settings.recipient], "subject": "Volt Monday brief",
                  "text": render(workspace, today)},
        )
        response.raise_for_status()


def main() -> None:
    """Preview or send the digest once, without waiting for Monday: python -m services.worker.digest --send"""
    import argparse
    import asyncio

    from qm.clock import SystemClock
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--send", action="store_true", help="Send one email now instead of printing a preview")
    args = parser.parse_args()
    settings = DigestSettings.configured()
    if settings is None:
        raise SystemExit("Set RESEND_API_KEY, DIGEST_FROM, DIGEST_TO and a 64-character DIGEST_WORKSPACE_KEY first.")

    async def run() -> None:
        store = Store()
        if store.engine is None:
            raise SystemExit("Set DATABASE_URL: the digest reads the workspace from Postgres.")
        try:
            workspace = await store.read(settings.workspace)
            if workspace is None:
                raise SystemExit("No workspace with that key. Open /api/workspace/digest-key in the browser you use.")
            today = SystemClock().today()
            if args.send:
                await deliver(store, settings, f"manual:{today.isoformat()}:{settings.workspace[:12]}", today)
                print(f"Sent the Monday brief to {settings.recipient}.")
            else:
                print(render(workspace, today))
        finally:
            await store.engine.dispose()

    asyncio.run(run())


if __name__ == "__main__":
    main()
