"""Study 3: rule or memory? A Turkish wug test (docs/CALISMA-3.md).

The model puts one suffix on one noun. The noun is one of three kinds:

- ``gercek``: a common word that follows vowel harmony (masal -> masallar);
- ``uydurma``: an invented twin of that word, with the same vowels and the same final
  sound but every other consonant changed (fadal -> fadallar), so no model can have seen
  it with a suffix;
- ``istisna``: a real loanword that breaks harmony (hayal -> hayaller, not hayallar).

Knowing the rule is enough for the twins and memory is enough for the real words; the
exceptions need the word itself. An error on an exception that follows the rule
(hayallar) is an over-regularisation, the mistake of a child who says "goed".

The prompt is the same for every item; only the noun and the suffix change. Twins and
exceptions end in a sound that does not alternate (no final p/ç/t/k before a vowel in the
regular words and the twins), because Turkish speakers themselves disagree on whether an
unknown word softens (Becker, Ketrez & Nevins 2011); harmony has one right answer.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from .morphology import Root, inflect
from .stats import wilson

KINDS = ("gercek", "uydurma", "istisna")

# (real word, invented twin). The twins keep the vowels and the final consonant and change
# every other consonant. They were picked by hand and then checked against the 50,000 most
# frequent Turkish words of the OpenSubtitles 2018 frequency list: none of them is in it,
# and none is one letter away from any of the 10,000 most frequent (docs/CALISMA-3.md, 3).
PAIRS = (
    ("masal", "fadal"),
    ("kartal", "famsal"),
    ("çakal", "dapal"),
    ("tavşan", "pamzan"),
    ("kumaş", "tuvaş"),
    ("balon", "tafon"),
    ("horoz", "tomoz"),
    ("defter", "nemser"),
    ("güneş", "büdeş"),
    ("deniz", "kepiz"),
    ("kömür", "tövür"),
    ("gümüş", "fünüş"),
)

# Loanwords whose suffixes take front vowels after a back last vowel: hayali, saatte, rolü.
EXCEPTIONS = (
    Root("hayal", harmony="e"),
    Root("sinyal", harmony="e"),
    Root("festival", harmony="e"),
    Root("final", harmony="e"),
    Root("ihtimal", harmony="e"),
    Root("saat", harmony="e"),
    Root("dikkat", harmony="e"),
    Root("rol", harmony="ü"),
    Root("gol", harmony="ü"),
    Root("alkol", harmony="ü"),
    Root("kontrol", harmony="ü"),
    Root("kabul", harmony="ü"),
)

# Suffix key (as in morphology.SUFFIXES) -> how the prompt names it, and examples on short
# native words outside the item set that show every shape the suffix takes. Like Berko's
# "This is a wug. Now there are two of them", the examples fix which suffix is meant
# (a 9B model otherwise writes the genitive for the accusative) without giving the answer.
SUFFIXES = {
    "pl": ("çokluk eki", "ev → evler, kol → kollar"),
    "loc": ("bulunma hâli eki", "ev → evde, kol → kolda, iş → işte, kuş → kuşta"),
    "acc": ("belirtme hâli eki", "ev → evi, kız → kızı, kol → kolu, göz → gözü"),
}


@dataclass(frozen=True)
class WugItem:
    id: str
    task: str
    kind: str
    pair: str  # the real word a twin was made from; for other kinds the word itself
    root: str
    suffix: str
    prompt: str
    answer: str
    rule: str  # the word as vowel harmony alone writes it; differs from answer for istisna

    @property
    def category(self) -> str:
        return self.kind


def wug_prompt(root: str, suffix: str) -> str:
    label, examples = SUFFIXES[suffix]
    return (
        "Bu soruda bir isme tek bir ek getireceksin. İsim gerçek bir Türkçe kelime olabilir ya "
        "da bu test için uydurulmuş olabilir. Uydurulmuşsa onu Türkçe kökenli, sıradan bir "
        "isim gibi çek.\n\n"
        f"Ek: {label}\n"
        f"Örnekler: {examples}\n\n"
        f"İsim: {root}\n\n"
        "Eki getirince oluşan tek kelimeyi yaz.\n"
        'Yanıtının son satırı yalnızca "Cevap: <kelime>" olsun.'
    )


def build() -> list[dict[str, Any]]:
    """The 108 items: for each of the 12 rows, the real word, its twin and one exception,
    each with the three suffixes. Kinds are interleaved so that any prefix is balanced."""
    rows = []
    for (real, twin), exception in zip(PAIRS, EXCEPTIONS, strict=True):
        for kind, root in (("gercek", Root(real)), ("uydurma", Root(twin)), ("istisna", exception)):
            for suffix in SUFFIXES:
                rows.append(
                    {
                        "id": f"wug-{kind}-{root.word}-{suffix}",
                        "kind": kind,
                        "pair": real if kind != "istisna" else root.word,
                        "root": root.word,
                        "suffix": suffix,
                        "prompt": wug_prompt(root.word, suffix),
                        "answer": inflect(root, [suffix]),
                        "rule": inflect(Root(root.word), [suffix]),
                    }
                )
    return rows


def _rate(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(k, n)
    # No observations: no interval either (NaN is not valid JSON and never equals itself).
    return {"value": k / n if n else None, "lo": lo if n else None, "hi": hi if n else None, "n": n}


def _share(clusters: list[list[int]]) -> float:
    total = sum(len(c) for c in clusters)
    return sum(sum(c) for c in clusters) / total if total else float("nan")


def _quantiles(samples: list[float]) -> tuple[float, float]:
    ordered = sorted(samples)
    return ordered[round(0.025 * (len(ordered) - 1))], ordered[round(0.975 * (len(ordered) - 1))]


def score_wug(
    items: list[WugItem], records: list[dict[str, Any]], seed: int = 0, resamples: int = 2000
) -> dict[str, Any]:
    """Accuracy by kind and the two gaps the study is about, with 95% intervals.

    The three suffixes of one word are not independent answers, so the intervals of the
    gaps come from a bootstrap that resamples words, not items: real words together with
    their twins for the memory gap (a paired design), real words and exceptions separately
    for the exception gap.
    """
    by_id = {item.id: item for item in items}
    rows = [(by_id[r["item_id"]], r) for r in records]
    answered = [r for _, r in rows if "response" in r]

    def rate(keep) -> dict[str, Any]:
        ys = [int(r["correct"]) for item, r in rows if keep(item, r)]
        return _rate(sum(ys), len(ys))

    present = [k for k in KINDS if any(item.kind == k for item, _ in rows)]
    by_kind = {k: rate(lambda item, r, k=k: item.kind == k) for k in present}
    finished = {
        k: rate(lambda item, r, k=k: item.kind == k and r.get("finish") == "stop") for k in present
    }
    by_suffix = {
        k: {
            s: rate(lambda item, r, k=k, s=s: item.kind == k and item.suffix == s) for s in SUFFIXES
        }
        for k in present
    }

    # word -> kind -> correctness of its items
    words: dict[str, dict[str, list[int]]] = {}
    for item, r in rows:
        words.setdefault(item.pair, {}).setdefault(item.kind, []).append(int(r["correct"]))
    paired = [w for w in words.values() if "gercek" in w and "uydurma" in w]
    exceptions = [w["istisna"] for w in words.values() if "istisna" in w]
    real = [w["gercek"] for w in words.values() if "gercek" in w]

    def gap(first: list[list[int]], second: list[list[int]], matched: bool) -> dict[str, Any]:
        samples = []
        for _ in range(resamples):
            if matched:  # a word and its twin are drawn together
                picks = [rng.randrange(len(first)) for _ in first]
                a, b = [first[i] for i in picks], [second[i] for i in picks]
            else:
                a = [first[rng.randrange(len(first))] for _ in first]
                b = [second[rng.randrange(len(second))] for _ in second]
            samples.append(_share(a) - _share(b))
        lo, hi = _quantiles(samples)
        return {"value": _share(first) - _share(second), "lo": lo, "hi": hi}

    rng = random.Random(seed)
    gaps: dict[str, Any] = {}
    if paired:
        gaps["ezber"] = gap([w["gercek"] for w in paired], [w["uydurma"] for w in paired], True)
    if real and exceptions:
        gaps["istisna"] = gap(real, exceptions, False)

    wrong = [(item, r) for item, r in rows if item.kind == "istisna" and not r["correct"]]
    regular = sum(1 for item, r in wrong if r.get("read") == item.rule)
    return {
        "accuracy": _rate(sum(int(r["correct"]) for _, r in rows), len(rows)),
        "by_kind": by_kind,
        "by_kind_finished": finished,
        "by_suffix": by_suffix,
        "gaps": gaps,
        # Of the wrong answers on exceptions, the share that is exactly the rule's word.
        "overregularization": _rate(regular, len(wrong)),
        "invalid_rate": sum(1 for r in answered if r["read"] is None) / len(answered)
        if answered
        else None,
        "truncated_rate": sum(1 for r in answered if r.get("finish") == "length") / len(answered)
        if answered
        else None,
        "refusal_rate": sum(1 for r in answered if r.get("finish") == "refusal") / len(answered)
        if answered
        else None,
        "errors": len(records) - len(answered),
        "items": len(rows),
        "item_scores": {r["item_id"]: float(r["correct"]) for _, r in rows},
    }
