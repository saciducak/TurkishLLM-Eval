"""Generated tasks with a difficulty knob: prompts, answer reading and scoring.

The two generated tasks (``akrabalik``: kinship reasoning, ``ekler``: word formation)
ask for one short answer. Every item has a level, so a model is described not by one
accuracy but by how its accuracy falls as the level rises. The headline number is the
level at which a fitted logistic curve crosses 50%, the model's "threshold". Unlike an
accuracy it does not saturate: a stronger model simply has a higher threshold, and a
threshold past the hardest level is reported as such instead of being extrapolated.
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from typing import Any

from .config import GENERATED_TASKS as GENERATED_TASKS  # re-exported
from .kinship import ASSUMPTIONS, TERMS, KinshipItem, genitive
from .kinship import generate as generate_kinship
from .morphology import SUFFIXES, MorphologyItem
from .morphology import generate as generate_morphology
from .stats import wilson
from .text import tr_lower


@dataclass(frozen=True)
class GenItem:
    id: str
    task: str
    level: int
    prompt: str
    answer: str


def kinship_prompt(item: KinshipItem) -> str:
    facts = "\n".join(f"{i}. {fact}" for i, fact in enumerate(item.facts, 1))
    return (
        f"Aşağıdaki cümleler tek bir aileyi anlatıyor. {ASSUMPTIONS}\n\n"
        f"{facts}\n\n"
        f"Soru: {item.target}, {genitive(item.ego)} nesi olur?\n\n"
        f"Yanıtını şu terimlerden biriyle ver: {', '.join(TERMS)}.\n"
        'Yanıtının son satırı yalnızca "Cevap: <terim>" olsun.'
    )


def morphology_prompt(item: MorphologyItem) -> str:
    steps = "\n".join(
        f"{i}. {SUFFIXES[key].form} ({SUFFIXES[key].label})"
        for i, key in enumerate(item.suffixes, 1)
    )
    return (
        "Aşağıdaki köke ekleri verilen sırayla ekle ve oluşan tek kelimeyi yaz. Ünlü uyumu "
        "(alıntı kelimelerdeki istisnalarıyla), ünsüz benzeşmesi, yumuşaması ve ikizleşmesi, "
        "kaynaştırma harfleri, zamir n'si ve ünlü düşmesi gibi ses kurallarını uygula. Anlamca "
        "alışılmadık bir kelime çıkabilir; yine de kurala uygun yaz.\n\n"
        f"Kök: {item.root}\n"
        f"Ekler:\n{steps}\n\n"
        "Gösterim: A = a/e, I = ı/i/u/ü, D = d/t, C = c/ç; parantez içindeki ses yalnızca "
        "gerektiğinde kullanılır.\n"
        'Yanıtının son satırı yalnızca "Cevap: <kelime>" olsun.'
    )


_CEVAP = re.compile(r"cevap\s*[:：]", re.IGNORECASE)
_DECORATION = re.compile(r"[*_`\"'“”‘’«»]")
_CIRCUMFLEX = str.maketrans("âîû", "aiu")
_WORD = re.compile(r"[a-zçğıöşü]+")
_TERM_STEMS = sorted(
    ((stem, term) for term, stems in TERMS.items() for stem in stems),
    key=lambda pair: -len(pair[0]),
)
_TERM_PATTERN = re.compile(
    r"(?<![a-zçğıöşü])(" + "|".join(re.escape(stem) for stem, _ in _TERM_STEMS) + r")"
)
_TERM_OF = dict(_TERM_STEMS)


def answer_segment(response: str) -> str:
    """The text after the last "Cevap:", or the last non-empty line if there is none."""
    text = _DECORATION.sub("", response)
    marks = list(_CEVAP.finditer(text))
    if marks:
        segment = text[marks[-1].end() :].strip().split("\n", 1)[0]
    else:
        lines = [line for line in text.splitlines() if line.strip()]
        segment = lines[-1] if lines else ""
    return tr_lower(segment).translate(_CIRCUMFLEX).strip()


def read_term(response: str) -> str | None:
    """The single kinship term the answer names; None if it names none or several."""
    found = {_TERM_OF[m.group(1)] for m in _TERM_PATTERN.finditer(answer_segment(response))}
    return found.pop() if len(found) == 1 else None


def read_word(response: str) -> str | None:
    """The single word the answer gives; None if the answer is not exactly one word."""
    words = _WORD.findall(answer_segment(response))
    return words[0] if len(words) == 1 else None


READERS = {"akrabalik": read_term, "ekler": read_word, "wug": read_word}


def read_answer(task: str, response: str) -> str | None:
    return READERS[task](response)


def _rate(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(k, n)
    # No observations: no interval either (NaN is not valid JSON and never equals itself).
    return {"value": k / n if n else None, "lo": lo if n else None, "hi": hi if n else None, "n": n}


def _fit_logistic(points: list[tuple[int, int]], ridge: float = 1e-3) -> tuple[float, float]:
    """Intercept and slope of P(correct) = 1 / (1 + exp(-(a + b * level))), by Newton's
    method with a tiny ridge penalty so that perfectly separated data still converge."""
    a = b = 0.0
    for _ in range(100):
        ga = gb = haa = hab = hbb = 0.0
        for x, y in points:
            p = 1 / (1 + math.exp(-max(-35.0, min(35.0, a + b * x))))
            w = p * (1 - p)
            ga += y - p
            gb += (y - p) * x
            haa += w
            hab += w * x
            hbb += w * x * x
        ga -= ridge * a
        gb -= ridge * b
        haa += ridge
        hbb += ridge
        det = haa * hbb - hab * hab
        if det <= 0:
            break
        da = (hbb * ga - hab * gb) / det
        db = (haa * gb - hab * ga) / det
        a, b = a + da, b + db
        if abs(da) < 1e-9 and abs(db) < 1e-9:
            break
    return a, b


def threshold(points: list[tuple[int, int]]) -> float:
    """Level at which the fitted curve crosses 50%. ``inf`` when the model stays above
    50% over the whole range, ``-inf`` when it never reaches it."""
    if not points:
        return math.nan
    levels = [x for x, _ in points]
    lo, hi = min(levels), max(levels)
    share = sum(y for _, y in points) / len(points)
    if share in (0.0, 1.0):
        return math.inf if share == 1.0 else -math.inf
    a, b = _fit_logistic(points)
    if b >= 0 or abs(b) < 1e-9:
        return math.inf if share > 0.5 else -math.inf
    crossing = -a / b
    if crossing > hi:
        return math.inf
    if crossing < lo:
        return -math.inf
    return crossing


def _rank(sorted_values: list[float], q: float) -> float:
    """Nearest-rank quantile; unlike interpolation it is well defined with infinities."""
    if not sorted_values:
        return math.nan
    return sorted_values[round(q * (len(sorted_values) - 1))]


def _encode(value: float, span: tuple[int, int]) -> float | str | None:
    """A threshold for JSON: a level, or ">9" / "<2" when it lies outside the levels."""
    if math.isnan(value):
        return None
    if math.isinf(value):
        return f">{span[1]}" if value > 0 else f"<{span[0]}"
    return value


def score_generated(
    items: list[GenItem], records: list[dict[str, Any]], seed: int = 0, resamples: int = 1000
) -> dict[str, Any]:
    by_id = {item.id: item for item in items}
    answered = [r for r in records if "response" in r]
    points = [(by_id[r["item_id"]].level, int(r["correct"])) for r in records]
    by_level: dict[int, list[int]] = {}
    for level, y in points:
        by_level.setdefault(level, []).append(y)

    # Stratified bootstrap: resample items inside each level, refit, read the crossing.
    rng = random.Random(seed)
    samples = sorted(
        threshold(
            [(level, ys[rng.randrange(len(ys))]) for level, ys in by_level.items() for _ in ys]
        )
        for _ in range(resamples)
    )
    n = len(answered)
    span = (min(by_level), max(by_level)) if by_level else (0, 0)
    return {
        "accuracy": _rate(sum(y for _, y in points), len(points)),
        "by_level": {str(level): _rate(sum(ys), len(ys)) for level, ys in sorted(by_level.items())},
        "threshold": {
            "value": _encode(threshold(points), span),
            "lo": _encode(_rank(samples, 0.025), span),
            "hi": _encode(_rank(samples, 0.975), span),
            "range": list(span),
        },
        "invalid_rate": sum(1 for r in answered if r["read"] is None) / n if n else None,
        "truncated_rate": sum(1 for r in answered if r.get("finish") == "length") / n
        if n
        else None,
        "refusal_rate": sum(1 for r in answered if r.get("finish") == "refusal") / n if n else None,
        "errors": len(records) - n,
        "items": len(points),
        "item_scores": {r["item_id"]: float(r["correct"]) for r in records},
    }


def build(task: str, seed: int, levels: list[int], per_level: int) -> list[dict[str, Any]]:
    """Rows of a generated dataset: the exact prompt, the gold answer and the parts it was
    made from, so that a reader can audit an item without running the generator."""
    if task == "akrabalik":
        return [
            {
                "id": item.id,
                "level": item.level,
                "prompt": kinship_prompt(item),
                "answer": item.answer,
                "facts": list(item.facts),
                "ego": item.ego,
                "target": item.target,
            }
            for item in generate_kinship(seed, levels, per_level)
        ]
    if task == "ekler":
        return [
            {
                "id": item.id,
                "level": item.level,
                "prompt": morphology_prompt(item),
                "answer": item.answer,
                "root": item.root,
                "suffixes": list(item.suffixes),
                "rules": list(item.rules),
                "kind": item.kind,
            }
            for item in generate_morphology(seed, levels, per_level)
        ]
    raise ValueError(f"üretilen görev değil: {task}")
