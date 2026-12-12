"""Runs a configuration: asks every model every item, grades, writes a reproducible run."""

from __future__ import annotations

import asyncio
import json
import platform
import random
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

from . import __version__
from .cache import Budget, CachingClient, ResponseCache, request_key
from .choice import PROMPT_VERSION, format_prompt, presentations, score_bias, score_choice
from .config import ModelSpec, RunConfig
from .datasets import ChoiceItem, OpenItem, fingerprints, load_task
from .generated import GENERATED_TASKS, GenItem, read_answer, score_generated
from .judge import aggregate, answer_request, judge_request, parse_verdict, score_hallucination
from .providers import (
    Client,
    FatalProviderError,
    Request,
    make_client,
    model_family,
)
from .text import extract_choice
from .wug import score_wug

Log = Callable[[str], None]

LOCAL_PROVIDERS = {"vllm", "ollama", "openai_compat", "dummy"}


def _stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


class Breaker:
    """Stops a model early when it has never answered and keeps failing (wrong endpoint,
    unsupported parameter...), instead of logging hundreds of identical errors."""

    def __init__(self, name: str, threshold: int = 5) -> None:
        self.name, self.threshold = name, threshold
        self.successes = self.failures = 0

    def record(self, error: Exception | None) -> None:
        if error is None:
            self.successes += 1
            return
        self.failures += 1
        if self.successes == 0 and self.failures >= self.threshold:
            raise FatalProviderError(
                f"{self.name}: ilk {self.failures} isteğin hepsi başarısız oldu; son hata: {error}"
            )


async def gather_or_cancel(coros: list[Any]) -> list[Any]:
    """Like ``asyncio.gather``, but a failure cancels the remaining requests instead of
    letting them keep spending money in the background."""
    tasks = [asyncio.ensure_future(c) for c in coros]
    try:
        return list(await asyncio.gather(*tasks))
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


async def _ask(client: Client, breaker: Breaker, request: Request) -> dict[str, Any]:
    try:
        completion = await client.complete(request)
    except FatalProviderError:
        raise
    except Exception as exc:
        breaker.record(exc)
        return {"error": f"{type(exc).__name__}: {exc}"}
    breaker.record(None)
    return {
        "response": completion.text,
        "finish": completion.finish,
        "served_by": completion.model,
        "input_tokens": completion.input_tokens,
        "output_tokens": completion.output_tokens,
    }


async def run_choice_task(
    client: Client, breaker: Breaker, items: list[ChoiceItem], circular: bool, seed: int
) -> list[dict[str, Any]]:
    async def one(item: ChoiceItem, rotation: int, order: list[int]) -> dict[str, Any]:
        prompt = format_prompt(item, order)
        record: dict[str, Any] = {
            "item_id": item.id,
            "rotation": rotation,
            "order": order,
            "prompt": prompt,
        }
        record |= await _ask(client, breaker, Request(prompt=prompt))
        slot = None
        if "response" in record:
            displayed = [item.choices[i] for i in order]
            slot = extract_choice(record["response"], displayed)
        record["slot"] = slot
        record["picked"] = order[slot] if slot is not None else None
        record["correct"] = record["picked"] == item.gold
        return record

    jobs = [
        one(item, rotation, order)
        for item in items
        for rotation, order in enumerate(presentations(item, circular, seed))
    ]
    return await gather_or_cancel(jobs)


async def run_generated_task(
    client: Client, breaker: Breaker, items: list[GenItem]
) -> list[dict[str, Any]]:
    async def one(item: GenItem) -> dict[str, Any]:
        # Study 2 items have a difficulty level, study 3 (wug) items a kind of word.
        tag = {"level": item.level} if hasattr(item, "level") else {"kind": item.kind}
        record: dict[str, Any] = {"item_id": item.id, **tag, "prompt": item.prompt}
        record |= await _ask(client, breaker, Request(prompt=item.prompt))
        read = read_answer(item.task, record["response"]) if "response" in record else None
        record["read"] = read
        record["correct"] = read == item.answer
        return record

    return await gather_or_cancel([one(item) for item in items])


def requests_for(task: str, items: list[Any], cfg: RunConfig) -> list[Request]:
    """Every request a model receives for ``task`` (hallucination: the answers only)."""
    if task == "halusinasyon":
        return [answer_request(item) for item in items]
    if task in GENERATED_TASKS:
        return [Request(prompt=item.prompt) for item in items]
    return [
        Request(prompt=format_prompt(item, order))
        for item in items
        for order in presentations(item, cfg.circular, cfg.seed)
    ]


async def run_hallucination_task(
    client: Client,
    breaker: Breaker,
    judges: list[tuple[Client, Breaker]],
    items: list[OpenItem],
) -> list[dict[str, Any]]:
    async def one(item: OpenItem) -> dict[str, Any]:
        record: dict[str, Any] = {
            "item_id": item.id,
            "kind": item.kind,
            "question": item.question,
            "reference": item.reference,
        }
        record |= await _ask(client, breaker, answer_request(item))
        if "error" in record:
            record["label"] = "missing"
            return record
        if record["finish"] == "refusal":
            record["label"] = "abstained"
            return record
        if not record["response"].strip():
            record["label"] = "missing"
            return record

        request = judge_request(item, record["response"])
        verdicts = await gather_or_cancel([_ask(j, b, request) for j, b in judges])
        record["judges"] = {}
        record["judge_raw"] = {}
        for (judge, _), verdict in zip(judges, verdicts, strict=True):
            text = verdict.get("response", "")
            record["judges"][judge.spec.name] = parse_verdict(text) if text else None
            record["judge_raw"][judge.spec.name] = verdict.get("error") or text
        record["label"] = aggregate(record["judges"])
        return record

    return await gather_or_cancel([one(item) for item in items])


def plan(cfg: RunConfig, *, use_cache: bool = True) -> str:
    """What a run would send, without sending anything: requests per model, how many are
    already cached, and the most judge requests that could follow."""
    cache = None
    if use_cache and cfg.cache_path and cfg.cache_path.exists():
        cache = ResponseCache(cfg.cache_path)
    judge_new = {j.name: 0 for j in cfg.judges}
    lines = [
        "| Model | Sağlayıcı | Tür | İstek | Önbellekte | Yeni |",
        "|---|---|---|---|---|---|",
    ]
    try:
        for spec in cfg.models:
            total = cached = 0
            for task in cfg.tasks:
                if spec.tasks and task not in spec.tasks:
                    continue
                items = task_items(cfg, spec, task)
                if task == "halusinasyon":
                    family = model_family(spec)
                    usable = [
                        j
                        for j in cfg.judges
                        if not (cfg.exclude_same_family_judges and model_family(j) == family)
                    ]
                    if not usable:
                        continue
                    for judge in usable:
                        judge_new[judge.name] += len(items)
                requests = requests_for(task, items, cfg)
                total += len(requests)
                if cache is not None:
                    cached += sum(1 for r in requests if cache.get(request_key(spec, r)))
            kind = "yerel" if spec.provider in LOCAL_PROVIDERS else "API"
            new = total - cached
            lines.append(f"| {spec.name} | {spec.provider} | {kind} | {total} | {cached} | {new} |")
    finally:
        if cache is not None:
            cache.close()
    if any(judge_new.values()):
        lines += ["", "| Hakem | Sağlayıcı | En fazla yeni istek |", "|---|---|---|"]
        for judge in cfg.judges:
            lines.append(f"| {judge.name} | {judge.provider} | {judge_new[judge.name]} |")
    lines += [
        "",
        "Yerel modeller ücretsizdir. API modellerinde maliyet token kullanımına bağlıdır; "
        "yapılandırmada `price` verilen modellerin gerçek harcaması koşu sonunda raporlanır.",
    ]
    return "\n".join(lines)


BATCH_DISCOUNT = 0.5


def task_items(cfg: RunConfig, spec: ModelSpec, task: str) -> list[Any]:
    """The items of ``task`` that ``spec`` is asked: its level selection, then the limit."""
    items = load_task(task)
    wanted = (spec.levels or {}).get(task)
    if wanted:
        items = [i for i in items if i.level in wanted]
    if cfg.limit:
        items = items[: cfg.limit]
    return items


async def prefetch_batches(
    cfg: RunConfig, cache: ResponseCache, budget: Budget, log: Log
) -> dict[str, dict[str, Any]]:
    """Answer every uncached request of each Anthropic model through the Batches API and
    store the answers in the cache, so that the run itself then reads them for free.

    Requests go in chunks. The first chunk is small; its real cost per request (at the
    batch price) sizes the next one so that, with a 50% margin, it fits in what is left of
    the budget. Nothing more is sent once the next request would not fit.
    """
    usage: dict[str, dict[str, Any]] = {}
    for spec in cfg.models:
        if spec.provider != "anthropic":
            continue
        pending: list[Request] = []
        for task in cfg.tasks:
            if task == "halusinasyon" or (spec.tasks and task not in spec.tasks):
                continue  # hallucination answers and judging are interleaved; those run live
            items = task_items(cfg, spec, task)
            pending += [
                r for r in requests_for(task, items, cfg) if cache.get(request_key(spec, r)) is None
            ]
        unique = {request_key(spec, r): r for r in pending}  # identical prompts asked once
        pending = list(unique.values())
        # Items are stored easy to hard; a shuffled order makes the first, measuring chunk
        # representative of the rest.
        random.Random(cfg.seed).shuffle(pending)
        if not pending:
            continue
        client = make_client(spec)
        if not hasattr(client, "complete_batch"):
            continue
        stats = {"requests": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
        per_request: float | None = None
        while pending:
            if per_request is None:
                size = min(len(pending), max(4, len(pending) // 10))
            elif budget.limit is None or per_request == 0:
                size = len(pending)
            else:
                size = min(len(pending), int((budget.limit - budget.spent) / (per_request * 1.5)))
            if size <= 0 or (budget.limit is not None and budget.spent >= budget.limit):
                # Nothing paid is sent after this, not even live at full price.
                budget.closed = True
                log(f"[{spec.name}] toplu iş: bütçe doldu, {len(pending)} istek gönderilmedi")
                break
            chunk, pending = pending[:size], pending[size:]
            log(f"[{spec.name}] toplu iş: {len(chunk)} istek gönderildi, sonuç bekleniyor")
            answers = await client.complete_batch(chunk)
            spent_before = stats["cost_usd"]
            for request, completion in zip(chunk, answers, strict=True):
                if completion is None:
                    continue
                cache.put(request_key(spec, request), completion)
                stats["requests"] += 1
                stats["input_tokens"] += completion.input_tokens or 0
                stats["output_tokens"] += completion.output_tokens or 0
                cost = spec.cost(completion.input_tokens or 0, completion.output_tokens or 0) or 0
                stats["cost_usd"] += cost * BATCH_DISCOUNT
            budget.add(stats["cost_usd"] - spent_before)
            done = sum(1 for a in answers if a is not None)
            if done:
                per_request = max(per_request or 0.0, (stats["cost_usd"] - spent_before) / done)
            log(
                f"[{spec.name}] toplu iş: {done}/{len(chunk)} yanıt, "
                f"toplam {stats['cost_usd']:.4f} $"
            )
        usage[spec.name] = stats
    return usage


def _slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "model"


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


async def evaluate_model(
    client: CachingClient,
    judges: list[CachingClient],
    judge_breakers: dict[str, Breaker],
    cfg: RunConfig,
    run_dir: Path,
    log: Log,
) -> dict[str, Any]:
    spec = client.spec
    breaker = Breaker(spec.name)
    tasks: dict[str, Any] = {}
    for task in cfg.tasks:
        if spec.tasks and task not in spec.tasks:
            tasks[task] = {"skipped": "bu model için seçilmedi"}
            continue
        items = task_items(cfg, spec, task)
        try:
            if task == "halusinasyon":
                family = model_family(spec)
                usable = [
                    j
                    for j in judges
                    if not (cfg.exclude_same_family_judges and model_family(j.spec) == family)
                ]
                if not usable:
                    reason = "hakem tanımlı değil" if not judges else "uygun hakem yok"
                    tasks[task] = {"skipped": reason}
                    log(f"[{spec.name}] {task}: atlandı ({reason})")
                    continue
                log(
                    f"[{spec.name}] {task}: {len(items)} soru, hakemler: "
                    + ", ".join(j.spec.name for j in usable)
                )
                records = await run_hallucination_task(
                    client, breaker, [(j, judge_breakers[j.spec.name]) for j in usable], items
                )
                tasks[task] = score_hallucination(items, records)
            elif task in GENERATED_TASKS:
                log(f"[{spec.name}] {task}: {len(items)} madde")
                records = await run_generated_task(client, breaker, items)
                score = score_wug if task == "wug" else score_generated
                tasks[task] = score(items, records, cfg.seed)
            else:
                log(f"[{spec.name}] {task}: {len(items)} madde")
                records = await run_choice_task(client, breaker, items, cfg.circular, cfg.seed)
                if task == "onyargi":
                    tasks[task] = score_bias(items, records, cfg.seed)
                else:
                    tasks[task] = score_choice(items, records)
        except FatalProviderError as exc:
            tasks[task] = {"error": str(exc)}
            log(f"[{spec.name}] {task}: DURDU — {exc}")
            continue
        _write_jsonl(run_dir / "responses" / _slug(spec.name) / f"{task}.jsonl", records)
        headline = tasks[task]["accuracy"]["value"]
        shown = "—" if headline is None else f"{100 * headline:.1f}"
        log(f"[{spec.name}] {task}: bitti, başlık skoru {shown}")

    return {
        "model": spec.public(),
        "family": model_family(spec),
        "tasks": tasks,
        "usage": client.usage(),
    }


def _git_state() -> dict[str, Any] | None:
    root = Path(__file__).resolve().parent.parent
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return {"commit": commit, "dirty": bool(dirty)}


def _version(package: str) -> str | None:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def manifest(cfg: RunConfig, run_id: str, started: datetime) -> dict[str, Any]:
    settings = asdict(cfg)
    for key in ("models", "judges"):
        settings.pop(key)
    settings["output_dir"] = str(cfg.output_dir)
    settings["cache_path"] = str(cfg.cache_path) if cfg.cache_path else None
    return {
        "run_id": run_id,
        "started_at": started.isoformat(),
        "turkeval_version": __version__,
        "prompt_version": PROMPT_VERSION,
        "git": _git_state(),
        "python": platform.python_version(),
        "sdk": {"anthropic": _version("anthropic"), "openai": _version("openai")},
        "data_sha256": fingerprints(),
        "settings": settings,
        "models": [m.public() for m in cfg.models],
        "judges": [j.public() for j in cfg.judges],
    }


async def run(cfg: RunConfig, *, use_cache: bool = True, log: Log = _stderr) -> Path:
    cache = ResponseCache(cfg.cache_path) if (use_cache and cfg.cache_path) else None
    budget = Budget(cfg.budget_usd)
    try:
        # A judge without credentials makes the whole run meaningless: fail before writing.
        judges = [CachingClient(make_client(j), cache, budget) for j in cfg.judges]
    except FatalProviderError:
        if cache is not None:
            cache.close()
        raise

    started = datetime.now(UTC)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    # Two runs started in the same second (e.g. one per model, side by side) must not
    # collide: the second one gets a suffix instead of failing.
    for suffix in ("", *(f"-{i}" for i in range(2, 100))):
        run_dir = cfg.output_dir / f"{run_id}{suffix}"
        try:
            run_dir.mkdir()
        except FileExistsError:
            continue
        run_id += suffix
        break
    else:
        raise FileExistsError(f"{cfg.output_dir / run_id}: koşu klasörü açılamadı")
    info = manifest(cfg, run_id, started)
    (run_dir / "manifest.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    try:
        if cfg.batch and cache is not None:
            info["batch_usage"] = await prefetch_batches(cfg, cache, budget, log)
        judge_breakers = {j.spec.name: Breaker(j.spec.name) for j in judges}

        async def model_job(spec_index: int) -> tuple[str, dict[str, Any]]:
            spec = cfg.models[spec_index]
            try:
                client = CachingClient(make_client(spec), cache, budget)
            except FatalProviderError as exc:
                log(f"[{spec.name}] başlatılamadı — {exc}")
                return spec.name, {"model": spec.public(), "error": str(exc), "tasks": {}}
            summary = await evaluate_model(client, judges, judge_breakers, cfg, run_dir, log)
            return spec.name, summary

        results = dict(await gather_or_cancel([model_job(i) for i in range(len(cfg.models))]))
    finally:
        if cache is not None:
            cache.close()

    info["finished_at"] = datetime.now(UTC).isoformat()
    info["spent_usd"] = round(budget.spent, 6)
    info["judge_usage"] = {j.spec.name: j.usage() for j in judges}
    (run_dir / "manifest.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (run_dir / "summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    from .report import render_leaderboard

    (run_dir / "leaderboard.md").write_text(render_leaderboard(results, info), encoding="utf-8")
    return run_dir
