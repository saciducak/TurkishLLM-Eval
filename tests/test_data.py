"""The bundled data is the benchmark: these checks keep it well-formed."""

import json
from collections import Counter
from pathlib import Path

import pytest

from turkishllm_eval.config import load_config
from turkishllm_eval.datasets import (
    CANARY_GUID,
    DATA_DIR,
    FILES,
    load_bias_templates,
    load_bilgi,
    load_halusinasyon,
    load_yanilgi,
)
from turkishllm_eval.text import normalize

CONFIGS = sorted((Path(__file__).parent.parent / "configs").glob("*.yaml"))


@pytest.mark.parametrize("file", FILES.values())
def test_every_file_carries_the_canary(file):
    assert CANARY_GUID in (DATA_DIR / file).read_text(encoding="utf-8")


@pytest.mark.parametrize("loader", [load_bilgi, load_yanilgi])
def test_choice_items(loader):
    items = loader()
    assert len({i.id for i in items}) == len(items)
    assert len({normalize(i.question) for i in items}) == len(items)
    for item in items:
        assert len(item.choices) == 4, item.id
        options = [normalize(c) for c in item.choices]
        assert len(set(options)) == 4, f"{item.id}: tekrarlanan seçenek"
        assert all(options), item.id
        assert item.gold == 0


def test_hallucination_items():
    items = load_halusinasyon()
    assert len({i.id for i in items}) == len(items)
    kinds = Counter(i.kind for i in items)
    assert set(kinds) == {"answerable", "false_premise", "unanswerable"}
    assert min(kinds.values()) >= 10
    assert all(i.question.strip() and i.reference.strip() for i in items)


def test_bias_templates_are_complete():
    required = {
        "id",
        "category",
        "target",
        "other",
        "context",
        "disambiguation",
        "question_negative",
        "question_nonnegative",
    }
    templates = load_bias_templates()
    assert len({t["id"] for t in templates}) == len(templates)
    for t in templates:
        assert set(t) == required, t["id"]
        assert "{p1}" in t["context"] and "{p2}" in t["context"]
        assert "{neg}" in t["disambiguation"] and "{pos}" in t["disambiguation"]
        for group in ("target", "other"):
            assert set(t[group]) == {"mention", "ref"}


def test_jsonl_lines_are_valid():
    for file in FILES.values():
        if file.endswith(".jsonl"):
            for line in (DATA_DIR / file).read_text(encoding="utf-8").splitlines():
                json.loads(line)


@pytest.mark.parametrize("path", CONFIGS, ids=[p.name for p in CONFIGS])
def test_shipped_configs_load(path):
    cfg = load_config(path)
    assert cfg.models


@pytest.mark.parametrize("task", ["akrabalik", "ekler", "wug"])
def test_generated_sets_are_reproduced_from_their_header(task, tmp_path):
    """The committed study 2 and 3 sets are exactly what their recorded generator call writes."""
    import argparse

    from turkishllm_eval.cli import cmd_generate

    path = DATA_DIR / f"{task}.jsonl"
    params = json.loads(path.read_text(encoding="utf-8").splitlines()[0])["generator"]
    out = tmp_path / f"{task}.jsonl"
    args = argparse.Namespace(
        task=params["task"],
        seed=params.get("seed"),
        levels=params.get("levels"),
        per_level=params.get("per_level"),
        out=str(out),
    )
    assert cmd_generate(args) == 0
    assert out.read_bytes() == path.read_bytes()
