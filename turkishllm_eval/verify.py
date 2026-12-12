"""Recompute a finished run from its saved raw responses, without calling any model.

Every number in ``summary.json`` has to follow from the prompts and answers kept under
``responses/``. Verification checks that each saved prompt is exactly the one the dataset
and the seed produce, reads every answer again with the current extraction rules, re-counts
the judges' votes and recomputes every statistic. Any score that comes out different from
the stored one is reported by its path, e.g. ``accuracy.value``.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .choice import format_prompt, presentations, score_bias, score_choice
from .datasets import ChoiceItem, OpenItem, fingerprints, load_task
from .generated import GENERATED_TASKS, GenItem, read_answer, score_generated
from .judge import aggregate, score_hallucination
from .runner import _slug
from .text import extract_choice
from .wug import score_wug


class VerificationError(ValueError):
    """The saved run cannot be recomputed from this code and data."""


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _reread_choices(
    items: list[ChoiceItem], records: list[dict[str, Any]], circular: bool, seed: int
) -> list[dict[str, Any]]:
    by_id = {item.id: item for item in items}
    for record in records:
        item = by_id[record["item_id"]]
        order = presentations(item, circular, seed)[record["rotation"]]
        if record["order"] != order or record["prompt"] != format_prompt(item, order):
            raise VerificationError(
                f"{item.id}: kaydedilen istem bu veri ve tohumla üretilen istemle aynı değil"
            )
        slot = None
        if "response" in record:
            slot = extract_choice(record["response"], [item.choices[i] for i in order])
        record["slot"] = slot
        record["picked"] = order[slot] if slot is not None else None
        record["correct"] = record["picked"] == item.gold
    return records


def _reread_generated(items: list[GenItem], records: list[dict[str, Any]]) -> list[dict]:
    by_id = {item.id: item for item in items}
    for record in records:
        item = by_id[record["item_id"]]
        if record["prompt"] != item.prompt:
            raise VerificationError(f"{item.id}: kaydedilen istem veri dosyasındakinden farklı")
        read = read_answer(item.task, record["response"]) if "response" in record else None
        record["read"] = read
        record["correct"] = read == item.answer
    return records


def _recount_votes(items: list[OpenItem], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {item.id: item for item in items}
    for record in records:
        item = by_id[record["item_id"]]
        if (record["question"], record["reference"]) != (item.question, item.reference):
            raise VerificationError(f"{item.id}: kaydedilen soru ya da referans veriden farklı")
        if "judges" in record:
            record["label"] = aggregate(record["judges"])
    return records


def _differences(saved: Any, fresh: Any, path: str = "") -> list[str]:
    if isinstance(saved, dict) and isinstance(fresh, dict):
        found = []
        for key in sorted(set(saved) | set(fresh)):
            where = f"{path}.{key}" if path else str(key)
            if key not in saved or key not in fresh:
                found.append(where)
            else:
                found += _differences(saved[key], fresh[key], where)
        return found
    if isinstance(saved, list) and isinstance(fresh, list):
        same = len(saved) == len(fresh) and not any(
            _differences(a, b) for a, b in zip(saved, fresh, strict=True)
        )
        return [] if same else [path]
    both_numbers = all(
        isinstance(v, int | float) and not isinstance(v, bool) for v in (saved, fresh)
    )
    if both_numbers:
        return [] if math.isclose(saved, fresh, rel_tol=1e-9, abs_tol=1e-12) else [path]
    return [] if saved == fresh else [path]


def verify(run_dir: Path) -> list[tuple[str, str, list[str]]]:
    """``(model, task, differing score paths)`` for every scored task of the run."""
    info = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    current = fingerprints()
    if any(current.get(name) != digest for name, digest in info["data_sha256"].items()):
        commit = (info.get("git") or {}).get("commit", "?")
        raise VerificationError(
            f"Veri dosyaları bu koşudakilerden farklı; koşunun kodunu alın: git checkout {commit}"
        )
    settings = info["settings"]
    results = []
    for name, entry in summary.items():
        for task, saved in entry.get("tasks", {}).items():
            path = run_dir / "responses" / _slug(name) / f"{task}.jsonl"
            if not path.is_file():  # skipped or stopped: nothing was scored
                continue
            items = load_task(task)
            if settings.get("limit"):
                items = items[: settings["limit"]]
            records = _read_jsonl(path)
            if task == "halusinasyon":
                fresh = score_hallucination(items, _recount_votes(items, records))
            elif task in GENERATED_TASKS:
                score = score_wug if task == "wug" else score_generated
                fresh = score(items, _reread_generated(items, records), settings["seed"])
            else:
                records = _reread_choices(items, records, settings["circular"], settings["seed"])
                if task == "onyargi":
                    fresh = score_bias(items, records, settings["seed"])
                else:
                    fresh = score_choice(items, records)
            fresh = json.loads(json.dumps(fresh, ensure_ascii=False))
            results.append((name, task, _differences(saved, fresh)))
    return results
