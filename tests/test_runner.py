import asyncio
import dataclasses
import json

import pytest
from helpers import FakeClient, constant_judge, oracle

from turkishllm_eval import runner
from turkishllm_eval.config import RunConfig
from turkishllm_eval.datasets import load_bilgi, load_onyargi, load_yanilgi
from turkishllm_eval.providers import FatalProviderError, Request


def gold_texts():
    texts = {}
    for item in load_bilgi() + load_yanilgi() + load_onyargi():
        texts[(item.context or "", item.question)] = item.choices[item.gold]
    return texts


def failing(request: Request) -> str:
    raise RuntimeError("sunucu yok")


@pytest.fixture
def patch_clients(monkeypatch):
    """Route make_client to scripted fakes keyed by model name."""
    registry = {}

    def make(spec):
        if spec.name not in registry:
            registry[spec.name] = FakeClient(spec, behaviours[spec.name])
        return registry[spec.name]

    behaviours = {}
    monkeypatch.setattr(runner, "make_client", make)
    return behaviours, registry


def config(tmp_path, models, judges=(), **kwargs):
    return RunConfig(
        models=list(models),
        judges=list(judges),
        **{"output_dir": tmp_path / "results", "cache_path": tmp_path / "cache.sqlite", **kwargs},
    )


def quiet(_):
    pass


def test_end_to_end_with_oracle_and_judges(tmp_path, spec, patch_clients):
    behaviours, registry = patch_clients
    behaviours.update(
        {
            "kahin": oracle(gold_texts()),
            "hakem-1": constant_judge("correct"),
            "hakem-2": constant_judge("correct"),
        }
    )
    price = {"input": 1.0, "output": 10.0}  # USD per million tokens
    cfg = config(
        tmp_path,
        [spec("kahin", family="a", price=price)],
        [spec("hakem-1", family="b", price=price), spec("hakem-2", family="c")],
        limit=6,
    )
    assert "| kahin | openai_compat | yerel | 72 | 0 | 72 |" in runner.plan(cfg)
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    # Everything is cached now, so the plan predicts no new requests.
    assert "| kahin | openai_compat | yerel | 72 | 72 | 0 |" in runner.plan(cfg)

    summary = json.loads((run_dir / "summary.json").read_text())
    tasks = summary["kahin"]["tasks"]
    for name in ("bilgi", "yanilgi", "onyargi"):
        assert tasks[name]["accuracy"]["value"] == 1.0
        assert tasks[name]["invalid_rate"] == 0.0
    assert tasks["halusinasyon"]["accuracy"]["value"] == 1.0
    assert tasks["halusinasyon"]["judge_agreement"]["unanimous"] == 1.0

    usage = summary["kahin"]["usage"]
    assert usage["live"] == 72
    assert usage["cost_usd"] == pytest.approx((72 * 100 * 1.0 + 72 * 10 * 10.0) / 1e6)

    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["judge_usage"]["hakem-1"]["live"] == 6
    assert manifest["judge_usage"]["hakem-2"]["cost_usd"] is None
    assert "bilinen harcaması" in (run_dir / "leaderboard.md").read_text()
    assert set(manifest["data_sha256"]) == {"bilgi", "yanilgi", "onyargi", "halusinasyon"}
    assert manifest["models"][0]["name"] == "kahin"
    assert "finished_at" in manifest
    assert "api_key" not in json.dumps(manifest)
    rows = (run_dir / "responses" / "kahin" / "bilgi.jsonl").read_text().splitlines()
    assert len(rows) == 6 * 4  # six questions, four rotations each
    assert (run_dir / "leaderboard.md").read_text().startswith("# TurkishLLM-Eval")

    # A second run is served entirely from the cache.
    calls_before = registry["kahin"].calls
    again = dataclasses.replace(cfg, output_dir=tmp_path / "results-2")
    run_dir2 = asyncio.run(runner.run(again, log=quiet))
    summary2 = json.loads((run_dir2 / "summary.json").read_text())
    assert registry["kahin"].calls == calls_before
    assert summary2["kahin"]["usage"]["live"] == 0
    assert summary2["kahin"]["usage"]["cost_usd"] == 0.0
    assert summary2["kahin"]["tasks"]["bilgi"] == summary["kahin"]["tasks"]["bilgi"]


def test_judges_from_the_same_family_are_excluded(tmp_path, spec, patch_clients):
    behaviours, _ = patch_clients
    behaviours.update({"aday": lambda r: "Bilmiyorum.", "hakem": constant_judge("correct")})
    cfg = config(
        tmp_path,
        [spec("aday", family="ayni")],
        [spec("hakem", family="ayni")],
        tasks=("halusinasyon",),
        limit=3,
    )
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    summary = json.loads((run_dir / "summary.json").read_text())
    assert summary["aday"]["tasks"]["halusinasyon"] == {"skipped": "uygun hakem yok"}


def test_broken_model_stops_without_affecting_others(tmp_path, spec, patch_clients):
    behaviours, registry = patch_clients
    behaviours.update({"bozuk": failing, "kahin": oracle(gold_texts())})
    cfg = config(
        tmp_path, [spec("bozuk"), spec("kahin")], tasks=("bilgi",), limit=10, cache_path=None
    )
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    summary = json.loads((run_dir / "summary.json").read_text())
    assert "error" in summary["bozuk"]["tasks"]["bilgi"]
    assert registry["bozuk"].calls < 40  # the breaker stopped it early
    assert summary["kahin"]["tasks"]["bilgi"]["accuracy"]["value"] == 1.0


def test_breaker_only_trips_before_any_success():
    breaker = runner.Breaker("x", threshold=2)
    breaker.record(None)
    for _ in range(10):
        breaker.record(RuntimeError("geçici"))
    fresh = runner.Breaker("y", threshold=2)
    fresh.record(RuntimeError("a"))
    with pytest.raises(FatalProviderError):
        fresh.record(RuntimeError("b"))


def test_saved_run_recomputes_exactly_and_tampering_is_caught(tmp_path, spec, patch_clients):
    from turkishllm_eval.verify import VerificationError, verify

    behaviours, _ = patch_clients
    behaviours.update({"kahin": oracle(gold_texts()), "hakem": constant_judge("correct")})
    cfg = config(tmp_path, [spec("kahin", family="a")], [spec("hakem", family="b")], limit=6)
    run_dir = asyncio.run(runner.run(cfg, log=quiet))

    results = verify(run_dir)
    assert {task for _, task, _ in results} == {"bilgi", "yanilgi", "onyargi", "halusinasyon"}
    assert all(not differences for *_, differences in results)

    path = run_dir / "responses" / "kahin" / "bilgi.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    rows[0]["response"] = "Bilmiyorum"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    changed = {task: d for _, task, d in verify(run_dir)}
    assert "accuracy.value" in changed["bilgi"]
    assert changed["yanilgi"] == []

    rows[0]["prompt"] += " (değiştirildi)"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    with pytest.raises(VerificationError):
        verify(run_dir)
