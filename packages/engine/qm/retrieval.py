"""BM25 over public catalogue evidence, with local open-weight semantic ranking."""

import os
import re
from collections import Counter
from collections.abc import Iterable
from functools import lru_cache
from importlib import import_module
from math import log1p
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal, Protocol

import structlog
from pydantic import BaseModel

from .catalogue import FACTS, TOOLS, Tool

MODEL = "BAAI/bge-small-en-v1.5"
WEIGHTS = "Qdrant/bge-small-en-v1.5-onnx-Q"
REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
TOOLS_LIST = tuple(TOOLS.values())
DOCUMENTS = tuple(
    " ".join([tool.name, tool.job, *tool.aliases, *[fact.quote for fact in FACTS if fact.tool == tool.id]])
    for tool in TOOLS_LIST
)
log = structlog.get_logger()
model_lock = Lock()


class Embedder(Protocol):
    def embed(self, documents: Iterable[str], *, batch_size: int) -> Iterable[Iterable[float]]: ...


class SearchResult(BaseModel):
    method: Literal["BM25 and BGE", "BM25"]
    tools: list[Tool]


def tokens(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.casefold())


def build_model(*, download: bool) -> Embedder:
    fastembed = import_module("fastembed")
    cache = Path(os.getenv("FASTEMBED_CACHE_PATH", ".embedding-cache")).resolve()
    snapshot = cache / ("models--" + WEIGHTS.replace("/", "--")) / "snapshots" / REVISION
    if download:
        hub = import_module("huggingface_hub")
        hub.snapshot_download(repo_id=WEIGHTS, revision=REVISION, cache_dir=cache,
                              allow_patterns=["*.json", "model_optimized.onnx", "vocab.txt"])
    if not (snapshot / "model_optimized.onnx").is_file():
        raise OSError("The pinned BGE weights have not been downloaded.")
    encoder: Embedder = fastembed.TextEmbedding(
        model_name=MODEL, cache_dir=str(cache), specific_model_path=str(snapshot),
        threads=1, providers=["CPUExecutionProvider"], local_files_only=True, enable_cpu_mem_arena=False,
    )
    return encoder


@lru_cache(maxsize=1)
def index() -> tuple[Embedder, list[list[float]]] | None:
    try:
        model = build_model(download=False)
        vectors = [list(row) for row in model.embed(DOCUMENTS, batch_size=8)]
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        log.info("semantic_search_unavailable", reason=type(exc).__name__)
        return None
    return model, vectors


def lexical(query: str) -> list[tuple[int, float]]:
    terms = set(tokens(query))
    frequencies = [Counter(tokens(item)) for item in DOCUMENTS]
    mean_length = sum(doc.total() for doc in frequencies) / len(DOCUMENTS)
    idf = {
        term: log1p((len(frequencies) - present + 0.5) / (present + 0.5))
        for term in terms if (present := sum(term in doc for doc in frequencies))
    }
    scores = []
    for i, doc in enumerate(frequencies):
        norm = 1.2 * (0.25 + 0.75 * doc.total() / mean_length)
        score = sum(weight * doc[term] * 2.2 / (doc[term] + norm) for term, weight in idf.items())
        if score:
            scores.append((i, score))
    return sorted(scores, key=lambda pair: -pair[1])


def search(query: str, *, semantic: bool) -> SearchResult:
    terms = lexical(query)
    if not semantic:
        return SearchResult(method="BM25", tools=[TOOLS_LIST[i] for i, _ in terms[:6]])
    with model_lock:
        stored = index()
        if stored is None:
            return SearchResult(method="BM25", tools=[TOOLS_LIST[i] for i, _ in terms[:6]])
        model, vectors = stored
        started = monotonic()
        try:
            needle = list(next(iter(model.embed([query], batch_size=1))))
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            log.info("semantic_query_failed", reason=type(exc).__name__)
            return SearchResult(method="BM25", tools=[TOOLS_LIST[i] for i, _ in terms[:6]])
        log.info("embedding_call", model=MODEL, provider="local CPU", input_texts=1, hosted_tokens=0,
                 latency_ms=round((monotonic() - started) * 1000))
    semantic_rank = sorted(
        range(len(vectors)),
        key=lambda i: -sum(a * b for a, b in zip(needle, vectors[i], strict=True)),
    )
    combined = {i: 1 / (10 + rank) for rank, i in enumerate(semantic_rank)}
    for rank, (i, _) in enumerate(terms):
        combined[i] += 1 / (10 + rank)
    matches = sorted(combined, key=lambda i: -combined[i])[:6]
    return SearchResult(method="BM25 and BGE", tools=[TOOLS_LIST[i] for i in matches])


if __name__ == "__main__":
    vector = next(iter(build_model(download=True).embed(["Quartermaster catalogue"], batch_size=1)))
    print(f"Loaded {MODEL} ({len(list(vector))} dimensions)")
