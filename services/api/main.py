"""Same-origin API. Founder actions update only the Volt ledger."""

import json
import os
import re
import secrets
from collections import OrderedDict
from contextlib import asynccontextmanager
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from time import monotonic
from typing import Literal
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ValidationError
from qm.catalogue import FACTS, TOOLS, export_csv
from qm.clock import SystemClock
from qm.decide import Card, Kind, Step, score
from qm.explain import Explanation, explain
from qm.ingest import Mapping, ParseError, read_statement
from qm.inputs import calendar_summary, usage_records
from qm.llm import Gateway
from qm.replay_statement import Outcome as ReplayOutcome
from qm.replay_statement import ReplayResult, replay
from qm.retrieval import SearchResult, search
from qm.sample import PROFILE, START
from qm.sample_shop import NAME as SHOP_NAME
from qm.sample_shop import PROFILE as SHOP_PROFILE
from qm.triggers import StageChange
from qm.workspace import (
    Action,
    Decision,
    Outcome,
    PilotResult,
    Profile,
    TaskEntry,
    View,
    Workspace,
    current_steps,
    view,
)
from sqlalchemy import text

from .store import Store

COOKIE = "qm_workspace"
MAX_UPLOAD = 2 * 1024 * 1024
store = Store()
clock = SystemClock()
gateway = Gateway()
requests: OrderedDict[tuple[str, str], tuple[int, int]] = OrderedDict()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    if store.engine is not None:
        await store.engine.dispose()


app = FastAPI(title="Volt", lifespan=lifespan)
# Compress HTML, JS and JSON. Starlette leaves text/event-stream uncompressed, so live updates still stream.
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def protect_workspace(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("sec-fetch-site") == "cross-site":
        return Response(status_code=403)
    path = request.url.path
    if path.startswith("/api/") and path != "/api/health":
        costly = path.startswith(("/api/workspace/upload/", "/api/workspace/explain/", "/api/catalogue/search"))
        bucket = "costly" if costly else "api"
        key = (request.client.host if request.client else "unknown", bucket)
        minute = int(monotonic() // 60)
        last, count = requests.pop(key, (minute, 0))
        count = count + 1 if last == minute else 1
        requests[key] = minute, count
        if len(requests) > 4096:
            requests.popitem(last=False)
        if count > (30 if costly else 180):
            return JSONResponse({"detail": "Too many requests. Try again in a minute."}, status_code=429,
                                headers={"Retry-After": "60"})
    response = await call_next(request)
    if request.url.path.startswith(("/api/workspace", "/api/events")):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def session_key(request: Request, response: Response) -> str:
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        token = secrets.token_urlsafe(32)
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=86400,
                        secure=os.getenv("COOKIE_SECURE") == "1")
    return sha256(token.encode()).hexdigest()


def replace_workspace(target: Workspace, source: Workspace) -> None:
    for field in Workspace.model_fields:
        setattr(target, field, getattr(source, field))


@app.get("/api/health")
async def health() -> dict[str, str]:
    if store.engine is not None:
        async with store.engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/catalogue")
def catalogue() -> dict:
    today = clock.today()
    return {"license": "CC BY 4.0", "as_of": today, "tools": list(TOOLS.values()),
            "facts": [fact.model_dump() | {"stale": fact.stale(today)} for fact in FACTS]}


EVIDENCE = Path(os.getenv("QM_EVIDENCE_DIR", "evals/reports"))


@app.get("/api/evidence")
def evidence() -> dict:
    """Measured evaluation results, written by `make evals`. Nothing here is typed by hand."""
    def read(name: str) -> dict | None:
        try:
            loaded = json.loads((EVIDENCE / name).read_text())
        except (OSError, ValueError):
            return None
        return loaded if isinstance(loaded, dict) else None

    summary = read("latest.json")
    if summary is None:
        raise HTTPException(503, "Evaluation results are not available on this server.")
    return summary | {"calibration": read("calibration.json")}


@app.get("/api/catalogue/search")
def search_catalogue(q: str = Query(min_length=2, max_length=160)) -> SearchResult:
    return search(q, semantic=os.getenv("SEMANTIC_ENABLED") == "1")


@app.get("/api/catalogue.csv")
def catalogue_csv() -> Response:
    return Response(export_csv(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=volt-catalogue.csv"})


@app.get("/api/sample")
def preview_sample() -> View:
    return view(Workspace(sample=True, profile=Profile(name="Lumen", **PROFILE)), START)


@app.get("/api/workspace")
async def workspace(request: Request, response: Response) -> View:
    async with store.edit(session_key(request, response)) as ws:
        return view(ws, clock.today())


@app.post("/api/workspace/sample")
async def load_sample(request: Request, response: Response, kind: Literal["lumen", "shop"] = "lumen") -> View:
    async with store.edit(session_key(request, response)) as ws:
        if ws.lines or ws.steps or ws.usage or ws.calendar:
            raise HTTPException(409, "Clear this workspace before loading a sample business.")
        if not ws.sample or ws.sample_kind != kind:
            profile = Profile(name="Lumen", **PROFILE) if kind == "lumen" else Profile(name=SHOP_NAME, **SHOP_PROFILE)
            replace_workspace(ws, Workspace(sample=True, sample_kind=kind, profile=profile))
        return view(ws, clock.today())


@app.post("/api/workspace/advance")
async def advance(request: Request, response: Response, days: Literal["7", "30"]) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if not ws.sample:
            raise HTTPException(409, "Time travel is available for the fictional sample businesses.")
        if (ws.clock - START).days + int(days) > 365:
            raise HTTPException(422, "The fictional timeline spans one year.")
        ws.clock += timedelta(days=int(days))
        return view(ws, clock.today())


@app.delete("/api/workspace")
async def forget(request: Request) -> Response:
    response = Response(status_code=204)
    token = request.cookies.get(COOKIE, "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        await store.delete(sha256(token.encode()).hexdigest())
    response.delete_cookie(COOKIE, httponly=True, samesite="strict", secure=os.getenv("COOKIE_SECURE") == "1")
    return response


@app.post("/api/workspace/upload/{kind}")
async def upload(
    request: Request, response: Response, kind: Literal["statement", "calendar", "usage"],
) -> View:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "Choose a file under 2 MB.")
        body.extend(chunk)
    raw = bytes(body)
    del body
    mapping = unquote(request.headers.get("x-column-mapping", ""))
    try:
        if kind == "statement":
            lines = read_statement(raw, Mapping.model_validate_json(mapping) if mapping else None)
        elif kind == "calendar":
            calendar = calendar_summary(raw)
        else:
            usage = usage_records(raw)
    except (ParseError, ValidationError) as exc:
        message = str(exc) if isinstance(exc, ParseError) else "Check the selected column mapping."
        raise HTTPException(422, message) from exc
    async with store.edit(session_key(request, response)) as ws:
        if ws.sample:
            raise HTTPException(409, "Clear Lumen before importing business data.")
        if kind == "statement":
            ws.lines = lines
            present = {charge.key for charge in view(ws, clock.today()).audit.charges}
            ws.matches = {key: value for key, value in ws.matches.items() if key in present}
        elif kind == "calendar":
            ws.calendar = calendar
        else:
            ws.usage = usage
        return view(ws, clock.today())


class Merchant(BaseModel):
    key: str
    tool: str | None


class ReplayLabels(BaseModel):
    labels: dict[str, tuple[ReplayOutcome, str]] = {}


@app.post("/api/replay")
async def replay_statement(request: Request, cutoff: date | None = None) -> ReplayResult:
    """Replay the audit on an uploaded statement. Nothing is stored; the result goes back to the founder only."""
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "Choose a file under 2 MB.")
        body.extend(chunk)
    raw_labels = unquote(request.headers.get("x-replay-labels", ""))
    try:
        lines = read_statement(bytes(body))
        labels = ReplayLabels.model_validate_json(raw_labels).labels if raw_labels else {}
        point = cutoff or max(line.date for line in lines) - timedelta(days=120)
        return replay(lines, point, labels={key.casefold(): value for key, value in labels.items()})
    except ParseError as exc:
        raise HTTPException(422, str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(422, "Check the confirmed outcomes.") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.put("/api/workspace/mapping")
async def confirm_merchant(request: Request, response: Response, merchant: Merchant) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if merchant.tool is not None and merchant.tool not in TOOLS:
            raise HTTPException(422, "Choose a catalogue tool or leave the merchant unmapped.")
        if merchant.key not in {item.key for item in view(ws, clock.today()).audit.charges}:
            raise HTTPException(404, "This charge is no longer in the workspace.")
        ws.matches[merchant.key] = merchant.tool
        return view(ws, clock.today())


@app.put("/api/workspace/profile")
async def profile(request: Request, response: Response, data: Profile) -> View:
    async with store.edit(session_key(request, response)) as ws:
        today = ws.clock if ws.sample else clock.today()
        if data.stage.strip() and data.stage.strip() != ws.profile.stage.strip():
            ws.stage_changes = [*ws.stage_changes[-9:], StageChange(at=today, before=ws.profile.stage, after=data.stage)]
        ws.profile = data.model_copy(update={"name": ws.profile.name}) if ws.sample else data
        return view(ws, clock.today())


@app.put("/api/workspace/workflow")
async def save_step(request: Request, response: Response, step: Step) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if not re.fullmatch(r"[a-zA-Z0-9-]{1,64}", step.id):
            raise HTTPException(422, "Invalid workflow identifier.")
        if not ws.sample and any(item.match != "confirmed" for item in view(ws, clock.today()).audit.charges):
            raise HTTPException(409, "Confirm each merchant mapping before saving workflows.")
        ws.steps = [item for item in ws.steps if item.id != step.id] + [step]
        return view(ws, clock.today())


@app.post("/api/workspace/task")
async def task(request: Request, response: Response, entry: TaskEntry) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if entry.workflow not in {step.id for step in current_steps(ws)}:
            raise HTTPException(404, "Workflow not found.")
        if entry.at > (ws.clock if ws.sample else clock.today()):
            raise HTTPException(422, "Choose a task date within your timeline.")
        if len(ws.tasks) >= 2000:
            raise HTTPException(422, "The workspace task log is full.")
        ws.tasks.append(entry)
        return view(ws, clock.today())


class Gut(BaseModel):
    workflow: str
    option: Kind


@app.put("/api/workspace/gut")
async def gut(request: Request, response: Response, data: Gut) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if data.workflow not in {item.id for item in current_steps(ws)}:
            raise HTTPException(404, "Workflow not found.")
        ws.gut.setdefault(data.workflow, data.option)
        return view(ws, clock.today())


@app.post("/api/compare")
def compare(step: Step) -> Card:
    return score(step)


@app.post("/api/workspace/decision")
async def decide(request: Request, response: Response, data: Action) -> View:
    async with store.edit(session_key(request, response)) as ws:
        cards = {item.step.id: item for item in view(ws, clock.today()).cards}
        card = cards.get(data.workflow)
        if not card:
            raise HTTPException(404, "Workflow not found.")
        if data.workflow not in ws.gut:
            raise HTTPException(409, "Record your gut call before making a decision.")
        if data.action == "Reject" and data.reason is None:
            raise HTTPException(422, "Choose a reason for rejecting.")
        today = ws.clock if ws.sample else clock.today()
        if data.action == "Defer" and (data.until is None or data.until <= today):
            raise HTTPException(422, "Choose a future date.")
        if data.action in {"Pilot", "Adopt"} and not any(
            option.kind == data.option and option.value is not None and not option.blocked
            for option in card.options
        ):
            raise HTTPException(422, "Choose an eligible option.")
        ws.decisions.append(Decision(**data.model_dump(), at=today, volume=card.step.volume,
                                     next_volume=card.flip.volume if card.flip else None))
        ws.dismissed_preferences.discard(data.workflow)
        return view(ws, clock.today())


@app.put("/api/workspace/pilot")
async def save_pilot(request: Request, response: Response, result: PilotResult) -> View:
    async with store.edit(session_key(request, response)) as ws:
        if not any(item.id == result.decision_id and item.action == "Pilot" for item in ws.decisions):
            raise HTTPException(404, "Pilot decision not found.")
        ws.pilots[result.decision_id] = result
        return view(ws, clock.today())


@app.put("/api/workspace/outcome")
async def save_outcome(request: Request, response: Response, outcome: Outcome) -> View:
    async with store.edit(session_key(request, response)) as ws:
        item = next((d for d in ws.decisions if d.id == outcome.decision_id and d.action == "Adopt"), None)
        today = ws.clock if ws.sample else clock.today()
        if item is None or (today - item.at).days < outcome.checkpoint:
            raise HTTPException(409, "The adoption outcome checkpoint is not due.")
        ws.outcomes = [old for old in ws.outcomes
                       if (old.decision_id, old.checkpoint) != (outcome.decision_id, outcome.checkpoint)]
        ws.outcomes.append(outcome)
        return view(ws, clock.today())


@app.delete("/api/workspace/preference/{workflow}")
async def remove_preference(request: Request, response: Response, workflow: str) -> View:
    async with store.edit(session_key(request, response)) as ws:
        ws.dismissed_preferences.add(workflow)
        return view(ws, clock.today())


@app.post("/api/workspace/explain/{workflow}")
async def explanation(request: Request, response: Response, workflow: str) -> Explanation:
    async with store.edit(session_key(request, response)) as ws:
        if workflow not in ws.gut:
            raise HTTPException(409, "Record your gut call before requesting an explanation.")
        card = next((item for item in view(ws, clock.today()).cards if item.step.id == workflow), None)
    if card is None:
        raise HTTPException(404, "Workflow not found.")
    return await explain(card, gateway)


@app.get("/api/workspace/digest-key")
def digest_key(request: Request, response: Response) -> dict[str, str]:
    return {"key": session_key(request, response)}


@app.get("/api/events")
async def events(request: Request):
    async def stream():
        import asyncio

        token = request.cookies.get(COOKIE, "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            return
        last = ""
        key = sha256(token.encode()).hexdigest()
        for _ in range(15):
            if await request.is_disconnected():
                return
            ws = await store.read(key)
            if ws is None:
                return
            fingerprint = sha256(ws.model_dump_json().encode()).hexdigest()
            if fingerprint != last:
                last = fingerprint
                yield f"event: revision\ndata: {json.dumps(fingerprint)}\n\n"
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})


# Compose and other single-container hosts serve the compiled UI on the API origin.
from fastapi.staticfiles import StaticFiles

public = Path(os.getenv("QM_PUBLIC_DIR", "public"))
if public.is_dir():
    app.mount("/", StaticFiles(directory=public, html=True), name="web")
