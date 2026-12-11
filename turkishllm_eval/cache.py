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
from typing import TYPE_CHECKING

from .providers import Client, Completion, FatalProviderError, Request

if TYPE_CHECKING:
    from .config import ModelSpec


def request_key(spec: ModelSpec, request: Request) -> str:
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


class BudgetExceeded(FatalProviderError):
    """The run's spending cap is reached; no further paid request is sent."""


class Budget:
    """A spending cap shared by every priced model and judge of a run.

    A request starts only while the money already spent is below the cap, so the overshoot
    is at most the requests that were in flight when the cap was reached (at most each
    model's ``concurrency``). Answers received before the stop stay in the cache, and a
    later run with a larger cap continues from there.
    """

    def __init__(self, limit_usd: float | None) -> None:
        self.limit = limit_usd
        self.spent = 0.0
        self.closed = False  # set when a batch stopped for lack of budget

    def check(self, name: str) -> None:
        if self.closed or (self.limit is not None and self.spent >= self.limit):
            raise BudgetExceeded(
                f"{name}: harcama sınırına ulaşıldı ({self.spent:.4f} $ / {self.limit:.2f} $)"
            )

    def add(self, cost: float | None) -> None:
        self.spent += cost or 0.0


class CachingClient:
    """Wraps a client with the cache and the model's concurrency limit, and counts real
    (uncached) calls for the run summary. Cache hits never wait for the limit."""

    def __init__(
        self, inner: Client, cache: ResponseCache | None, budget: Budget | None = None
    ) -> None:
        self.inner = inner
        self.budget = budget
        self.spec = inner.spec
        self.cache = cache
        self._limit = asyncio.Semaphore(max(1, inner.spec.concurrency))
        self.live_calls = 0
        self.cached_calls = 0
        self.live_input_tokens = 0
        self.live_output_tokens = 0

    async def complete(self, request: Request) -> Completion:
        key = request_key(self.spec, request) if self.cache else None
        if key is not None and self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                self.cached_calls += 1
                return hit
        async with self._limit:
            if self.budget is not None and self.spec.price:
                self.budget.check(self.spec.name)
            completion = await self.inner.complete(request)
        self.live_calls += 1
        self.live_input_tokens += completion.input_tokens or 0
        self.live_output_tokens += completion.output_tokens or 0
        if self.budget is not None:
            self.budget.add(
                self.spec.cost(completion.input_tokens or 0, completion.output_tokens or 0)
            )
        if key is not None and self.cache is not None:
            self.cache.put(key, completion)
        return completion

    def usage(self) -> dict[str, float | int | None]:
        """What this run actually sent to the provider (cache hits cost nothing)."""
        return {
            "live": self.live_calls,
            "cached": self.cached_calls,
            "input_tokens": self.live_input_tokens,
            "output_tokens": self.live_output_tokens,
            "cost_usd": self.spec.cost(self.live_input_tokens, self.live_output_tokens),
        }
