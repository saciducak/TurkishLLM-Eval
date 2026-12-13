import json

import pytest

from turkishllm_eval.datasets import load_task
from turkishllm_eval.generated import read_answer
from turkishllm_eval.morphology import BACK, LEXICON, VOWELS
from turkishllm_eval.wug import EXCEPTIONS, KINDS, PAIRS, SUFFIXES, build, score_wug

ITEMS = load_task("wug")


def _consonants(word: str) -> list[tuple[int, str]]:
    return [(i, ch) for i, ch in enumerate(word) if ch not in VOWELS]


@pytest.mark.parametrize(("real", "twin"), PAIRS)
def test_twin_keeps_vowels_and_final_sound_and_changes_every_other_consonant(real, twin):
    assert len(twin) == len(real)
    assert [(i, ch) for i, ch in enumerate(twin) if ch in VOWELS] == [
        (i, ch) for i, ch in enumerate(real) if ch in VOWELS
    ]
    assert twin[-1] == real[-1]
    for (i, a), (_, b) in zip(_consonants(real)[:-1], _consonants(twin)[:-1], strict=True):
        assert a != b, f"{twin}: {i}. ses {real} ile aynı"


def test_twins_and_real_words_avoid_alternating_finals_and_known_roots():
    known = {root.word for root in LEXICON}
    for real, twin in PAIRS:
        assert real[-1] not in "pçtk"  # unknown words soften unpredictably
        assert twin not in known and twin not in {r for r, _ in PAIRS}


def test_exceptions_have_a_back_last_vowel_and_front_suffixes():
    for root in EXCEPTIONS:
        last = next(ch for ch in reversed(root.word) if ch in VOWELS)
        assert last in BACK and root.harmony in ("e", "ü")


GOLD = {
    "wug-gercek-masal-pl": ("masallar", "masallar"),
    "wug-gercek-kumaş-loc": ("kumaşta", "kumaşta"),
    "wug-gercek-kömür-acc": ("kömürü", "kömürü"),
    "wug-uydurma-fadal-acc": ("fadalı", "fadalı"),
    "wug-uydurma-büdeş-loc": ("büdeşte", "büdeşte"),
    "wug-uydurma-tafon-acc": ("tafonu", "tafonu"),
    "wug-istisna-hayal-pl": ("hayaller", "hayallar"),
    "wug-istisna-saat-loc": ("saatte", "saatta"),
    "wug-istisna-saat-acc": ("saati", "saatı"),
    "wug-istisna-rol-acc": ("rolü", "rolu"),
    "wug-istisna-kabul-pl": ("kabuller", "kabullar"),
}


@pytest.mark.parametrize(("item_id", "forms"), GOLD.items())
def test_gold_and_rule_forms(item_id, forms):
    item = next(i for i in ITEMS if i.id == item_id)
    assert (item.answer, item.rule) == forms


def test_set_is_balanced_and_prompts_differ_only_in_noun_and_suffix():
    assert len(ITEMS) == 108
    for kind in KINDS:
        assert sum(i.kind == kind for i in ITEMS) == 36
    assert all((i.answer == i.rule) == (i.kind != "istisna") for i in ITEMS)
    for suffix in SUFFIXES:
        prompts = {i.prompt.replace(f"İsim: {i.root}\n", "") for i in ITEMS if i.suffix == suffix}
        assert len(prompts) == 1
    assert [row["id"] for row in build()] == [i.id for i in ITEMS]


def test_answers_are_read_as_one_word():
    assert read_answer("wug", "Kural gereği ince ünlü.\n\nCevap: **Hayaller**") == "hayaller"
    assert read_answer("wug", "Cevap: hayal ler") is None


def _records(answer_of):
    records = []
    for item in ITEMS:
        read = answer_of(item)
        records.append(
            {
                "item_id": item.id,
                "kind": item.kind,
                "response": f"Cevap: {read}",
                "finish": "stop",
                "read": read,
                "correct": read == item.answer,
            }
        )
    return records


def test_a_rule_follower_gets_twins_right_and_overregularises_every_exception():
    score = score_wug(ITEMS, _records(lambda item: item.rule), seed=1, resamples=200)
    assert score["by_kind"]["gercek"]["value"] == 1.0
    assert score["by_kind"]["uydurma"]["value"] == 1.0
    assert score["by_kind"]["istisna"]["value"] == 0.0
    assert score["gaps"]["ezber"] == {"value": 0.0, "lo": 0.0, "hi": 0.0}
    assert score["gaps"]["istisna"]["value"] == 1.0
    assert score["overregularization"]["value"] == 1.0
    assert score["overregularization"]["n"] == 36


def test_a_memoriser_gets_real_words_right_and_twins_wrong():
    def answer(item):
        return item.root if item.kind == "uydurma" else item.answer

    score = score_wug(ITEMS, _records(answer), seed=1, resamples=200)
    assert score["gaps"]["ezber"]["value"] == 1.0
    assert score["gaps"]["istisna"]["value"] == 0.0
    assert score["overregularization"]["n"] == 0


def test_gap_interval_covers_its_value_and_is_reproducible():
    def answer(item):
        # wrong on the twins of the first four rows only
        return item.root if item.kind == "uydurma" and item.pair in dict(PAIRS[:4]) else item.answer

    first = score_wug(ITEMS, _records(answer), seed=7, resamples=500)
    second = score_wug(ITEMS, _records(answer), seed=7, resamples=500)
    gap = first["gaps"]["ezber"]
    assert gap["lo"] <= gap["value"] <= gap["hi"]
    assert gap["value"] == pytest.approx(4 / 12)
    assert first == second


def test_a_perfect_model_has_no_overregularisation_interval_and_scores_are_strict_json():
    score = score_wug(ITEMS, _records(lambda item: item.answer), seed=1, resamples=200)
    assert score["overregularization"] == {"value": None, "lo": None, "hi": None, "n": 0}
    json.dumps(score, allow_nan=False)  # NaN would not survive verify (NaN != NaN)
