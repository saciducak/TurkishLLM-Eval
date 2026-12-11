"""SQLite response cache.

The key covers everything that can change a model's answer: provider, model id, endpoint,
generation parameters, token limit, system prompt, prompt and output schema. Re-running the
same configuration therefore costs nothing, an interrupted run resumes where it stopped,
and scoring can be changed and recomputed without new API calls. Refusals and truncated
answers are outcomes of that exact configuration and are stored too; failed requests
are not.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sqlite3
from pathlib import Path

from .providers import Client, Completion, Request


def request_key(client: Client, request: Request) -> str:
    spec = client.spec
    material = {
        "provider": spec.provider,
        "model": spec.model,
        "base_url": spec.base_url,
        "max_tokens": spec.max_tokens,
        "params": spec.params,
        "system": request.system,
        "prompt": request.prompt,
        "schema": request.schema,
    }
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


class ResponseCache:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, completion TEXT NOT NULL)"
        )
        self._db.commit()

    def get(self, key: str) -> Completion | None:
        row = self._db.execute("SELECT completion FROM responses WHERE key = ?", (key,)).fetchone()
        return Completion.from_dict(json.loads(row[0])) if row else None

    def put(self, key: str, completion: Completion) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO responses (key, completion) VALUES (?, ?)",
            (key, json.dumps(completion.to_dict(), ensure_ascii=False)),
        )
        self._db.commit()

    def close(self) -> None:
        self._db.close()


class CachingClient:
    """Wraps a client with the cache and the model's concurrency limit, and counts real
    (uncached) calls for the run summary. Cache hits never wait for the limit."""

    def __init__(self, inner: Client, cache: ResponseCache | None) -> None:
        self.inner = inner
        self.spec = inner.spec
        self.cache = cache
        self._limit = asyncio.Semaphore(max(1, inner.spec.concurrency))
        self.live_calls = 0
        self.cached_calls = 0

    async def complete(self, request: Request) -> Completion:
        key = request_key(self.inner, request) if self.cache else None
        if key is not None and self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                self.cached_calls += 1
                return hit
        async with self._limit:
            completion = await self.inner.complete(request)
        self.live_calls += 1
        if key is not None and self.cache is not None:
            self.cache.put(key, completion)
        return completion
