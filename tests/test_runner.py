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
    assert set(manifest["data_sha256"]) == {
        "bilgi",
        "yanilgi",
        "onyargi",
        "halusinasyon",
        "akrabalik",
        "ekler",
        "wug",
    }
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


def generated_gold():
    from turkishllm_eval.datasets import load_generated

    return {
        item.prompt: item.answer for task in ("akrabalik", "ekler") for item in load_generated(task)
    }


def test_generated_tasks_score_verify_and_respect_the_budget(tmp_path, spec, patch_clients):
    from turkishllm_eval.verify import verify

    gold = generated_gold()
    behaviours, registry = patch_clients
    behaviours.update(
        {
            "bilen": lambda r: f"Biraz düşündüm.\n**Cevap:** {gold[r.prompt]}",
            "yanılan": lambda r: "Cevap: dünür",
            "pahalı": lambda r: f"Cevap: {gold[r.prompt]}",
        }
    )
    price = {"input": 1000.0, "output": 1000.0}  # 0.11 $ per call: the cap stops it at once
    cfg = config(
        tmp_path,
        [spec("bilen"), spec("yanılan"), spec("pahalı", family="x", price=price)],
        tasks=("akrabalik", "ekler"),
        budget_usd=0.2,
    )
    cfg = dataclasses.replace(
        cfg, models=[dataclasses.replace(m, concurrency=1) for m in cfg.models]
    )
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    summary = json.loads((run_dir / "summary.json").read_text())

    knows = summary["bilen"]["tasks"]["akrabalik"]
    assert knows["accuracy"]["value"] == 1.0
    assert knows["threshold"]["value"].startswith(">")
    assert knows["invalid_rate"] == 0.0
    wrong = summary["yanılan"]["tasks"]["ekler"]
    assert wrong["accuracy"]["value"] == 0.0
    assert wrong["threshold"]["value"].startswith("<")

    # Two paid calls fit under 0.2 $; the third is never sent.
    assert registry["pahalı"].calls == 2
    assert "harcama sınırına" in summary["pahalı"]["tasks"]["akrabalik"]["error"]
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["spent_usd"] == pytest.approx(0.22)
    assert "Akrabalık" in (run_dir / "leaderboard.md").read_text()

    results = verify(run_dir)
    assert results and all(not diffs for _, _, diffs in results)


class FakeBatchClient:
    """Answers every request correctly through a fake batch endpoint."""

    def __init__(self, spec, gold):
        self.spec, self.gold, self.batches, self.calls = spec, gold, [], 0

    async def complete(self, request):
        self.calls += 1
        raise AssertionError("everything should come from the batch")

    async def complete_batch(self, requests):
        from turkishllm_eval.providers import Completion

        self.batches.append(len(requests))
        return [
            Completion(f"Cevap: {self.gold[r.prompt]}", "stop", "fake", 1000, 1000)
            for r in requests
        ]


def test_batches_fill_the_cache_within_the_budget(tmp_path, spec, monkeypatch):
    gold = generated_gold()
    fakes = {}

    def make(s):
        return fakes.setdefault(s.name, FakeBatchClient(s, gold))

    monkeypatch.setattr(runner, "make_client", make)
    price = {"input": 50.0, "output": 50.0}  # 0.1 $ per request, 0.05 $ at batch price
    model = dataclasses.replace(spec("toplu", family="x", price=price), provider="anthropic")
    # 20 items: the first, measuring chunk is then the minimum of 4 whatever the data size.
    cfg = config(tmp_path, [model], tasks=("ekler",), budget_usd=0.5, batch=True, limit=20)
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    manifest = json.loads((run_dir / "manifest.json").read_text())

    fake = fakes["toplu"]
    # A small first chunk measures the cost per request (0.05 $); each later chunk must fit
    # in what is left with a 50% margin: 0.3 / 0.075 -> 3, 0.15 / 0.075 -> 2, then none.
    assert fake.batches == [4, 3, 2]
    assert manifest["batch_usage"]["toplu"]["cost_usd"] == pytest.approx(0.45)
    assert manifest["spent_usd"] == pytest.approx(0.45)
    assert fake.calls == 0  # the rest is not sent live at full price either
    summary = json.loads((run_dir / "summary.json").read_text())
    assert "harcama sınırına" in summary["toplu"]["tasks"]["ekler"]["error"]
    assert "toplu iş: toplu" in (run_dir / "leaderboard.md").read_text()


def test_level_selection_asks_a_model_only_those_levels(tmp_path, spec, patch_clients):
    from turkishllm_eval.verify import verify

    gold = generated_gold()
    behaviours, registry = patch_clients
    behaviours["secici"] = lambda r: f"Cevap: {gold[r.prompt]}"
    behaviours["hepsi"] = lambda r: "Cevap: kitap"
    model = dataclasses.replace(spec("secici"), levels={"ekler": (2, 3)})
    cfg = config(tmp_path, [model, spec("hepsi")], tasks=("ekler",))
    run_dir = asyncio.run(runner.run(cfg, log=quiet))
    # The selective model ranks first; its levels must not hide the other model's columns.
    board = (run_dir / "leaderboard.md").read_text()
    header = next(line for line in board.splitlines() if line.startswith("| Model | Eşik"))
    assert "| S1 |" in header and "| S11 |" in header
    row = next(line for line in board.splitlines() if line.startswith("| secici |"))
    assert row.split(" | ")[3] == "—"  # S1 was not asked
    scored = json.loads((run_dir / "summary.json").read_text())["secici"]["tasks"]["ekler"]
    assert set(scored["by_level"]) == {"2", "3"}
    assert scored["accuracy"]["value"] == 1.0
    assert registry["secici"].calls == scored["items"]
    results = verify(run_dir)
    assert results and all(not diffs for _, _, diffs in results)


def test_runs_started_in_the_same_second_get_their_own_folders(tmp_path, spec, monkeypatch):
    from datetime import UTC, datetime

    fixed = datetime(2026, 12, 11, 20, 43, 35, tzinfo=UTC)

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed

    monkeypatch.setattr(runner, "datetime", Frozen)
    cfg = config(tmp_path, [spec("rastgele", provider="dummy", model="random")], tasks=("ekler",))
    first = asyncio.run(runner.run(cfg, log=quiet))
    second = asyncio.run(runner.run(cfg, log=quiet))
    assert first.name == "20261211-204335"
    assert second.name == "20261211-204335-2"
    assert json.loads((second / "manifest.json").read_text())["run_id"] == second.name
