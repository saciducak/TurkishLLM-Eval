"""Runs a configuration: asks every model every item, grades, writes a reproducible run."""

from __future__ import annotations

import asyncio
import json
import platform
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
from .cache import CachingClient, ResponseCache, request_key
from .choice import PROMPT_VERSION, format_prompt, presentations, score_bias, score_choice
from .config import RunConfig
from .datasets import ChoiceItem, OpenItem, fingerprints, load_task
from .judge import aggregate, answer_request, judge_request, parse_verdict, score_hallucination
from .providers import Client, FatalProviderError, Request, make_client, model_family
from .text import extract_choice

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
                items = load_task(task)
                if cfg.limit:
                    items = items[: cfg.limit]
                if task == "halusinasyon":
                    family = model_family(spec)
                    usable = [
                        j
                        for j in cfg.judges
                        if not (cfg.exclude_same_family_judges and model_family(j) == family)
                    ]
                    if not usable:
                        continue
                    requests = [answer_request(item) for item in items]
                    for judge in usable:
                        judge_new[judge.name] += len(items)
                else:
                    requests = [
                        Request(prompt=format_prompt(item, order))
                        for item in items
                        for order in presentations(item, cfg.circular, cfg.seed)
                    ]
                total += len(requests)
                if cache is not None:
                    cached += sum(1 for r in requests if cache.get(request_key(spec, r)))
            kind = "yerel" if spec.provider in LOCAL_PROVIDERS else "API"
            new = total - cached
            lines.append(f"| {spec.name} | {spec.provider} | {kind} | {total} | {cached} | {new} |")
    finally:
        if cache is not None:
            cache.close()
    if judge_new:
        lines += ["", "| Hakem | Sağlayıcı | En fazla yeni istek |", "|---|---|---|"]
        for judge in cfg.judges:
            lines.append(f"| {judge.name} | {judge.provider} | {judge_new[judge.name]} |")
    lines += [
        "",
        "Yerel modeller ücretsizdir. API modellerinde maliyet token kullanımına bağlıdır; "
        "yapılandırmada `price` verilen modellerin gerçek harcaması koşu sonunda raporlanır.",
    ]
    return "\n".join(lines)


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
        items = load_task(task)
        if cfg.limit:
            items = items[: cfg.limit]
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
    try:
        # A judge without credentials makes the whole run meaningless: fail before writing.
        judges = [CachingClient(make_client(j), cache) for j in cfg.judges]
    except FatalProviderError:
        if cache is not None:
            cache.close()
        raise

    started = datetime.now(UTC)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    run_dir = cfg.output_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    info = manifest(cfg, run_id, started)
    (run_dir / "manifest.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    try:
        judge_breakers = {j.spec.name: Breaker(j.spec.name) for j in judges}

        async def model_job(spec_index: int) -> tuple[str, dict[str, Any]]:
            spec = cfg.models[spec_index]
            try:
                client = CachingClient(make_client(spec), cache)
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
