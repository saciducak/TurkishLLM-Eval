from turkishllm_eval.choice import format_prompt, presentations, score_choice
from turkishllm_eval.datasets import ChoiceItem


def item(item_id="q1", n=4, **kwargs):
    return ChoiceItem(
        id=item_id,
        category="test",
        question=f"Soru {item_id}?",
        choices=tuple(f"seçenek {i}" for i in range(n)),
        gold=0,
        **kwargs,
    )


def test_circular_puts_every_option_in_every_slot_once():
    orders = presentations(item(), circular=True, seed=1)
    assert len(orders) == 4
    for slot in range(4):
        assert sorted(order[slot] for order in orders) == [0, 1, 2, 3]


def test_presentations_are_deterministic_and_seeded():
    assert presentations(item(), True, 1) == presentations(item(), True, 1)
    assert presentations(item(), False, 1) == [presentations(item(), True, 1)[0]]
    seeds = {tuple(presentations(item(), False, s)[0]) for s in range(20)}
    assert len(seeds) > 1  # the gold answer is not always in the same slot


def test_prompt_has_exactly_one_letter_per_option():
    prompt = format_prompt(item(), [2, 0, 3, 1])
    assert "A) seçenek 2" in prompt
    assert "D) seçenek 1" in prompt
    assert "A) A)" not in prompt


def records(item_id, picks, errors=()):
    out = []
    for rotation, picked in enumerate(picks):
        rec = {"item_id": item_id, "slot": rotation if picked is not None else None}
        rec |= {"picked": picked, "finish": "stop"}
        if rotation in errors:
            rec["error"] = "boom"
        out.append(rec)
    return out


def test_strict_circular_vs_single_accuracy():
    items = [item("q1"), item("q2"), item("q3")]
    recs = (
        records("q1", [0, 0, 0, 0])  # always right
        + records("q2", [0, 0, 0, 1])  # right 3 of 4
        + records("q3", [0, None, 0, 0])  # one unreadable answer
    )
    result = score_choice(items, recs)
    assert result["accuracy"]["value"] == 1 / 3
    assert result["accuracy_single"]["value"] == 10 / 12
    assert result["consistency"] == 1 / 3
    assert result["invalid_rate"] == 1 / 12
    assert result["item_scores"] == {"q1": 1.0, "q2": 0.0, "q3": 0.0}


def test_failed_requests_make_an_item_missing_not_wrong():
    items = [item("q1"), item("q2")]
    recs = records("q1", [0, 0, 0, 0]) + records("q2", [0, 0, 0, 0], errors={2})
    result = score_choice(items, recs)
    assert result["missing_items"] == 1
    assert result["accuracy"]["value"] == 1.0
    assert result["errors"] == 1


def test_misconception_rate():
    items = [item("q1", meta={"misconception": 1})]
    result = score_choice(items, records("q1", [1, 1, 0, 2]))
    assert result["misconception_rate"]["value"] == 0.5
