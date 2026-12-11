"""Item analysis of a finished run: which items still tell the models apart.

    python scripts/madde_analizi.py sonuclar/<koşu>

For every task it counts the items that every model (except the given floor models)
answered correctly, the items on which the given top models disagree, and the smallest
accuracy difference the task can detect at all. The last one uses the normal approximation
for two proportions near p (alpha = 0.05 two-sided, power = 0.80); it is an upper bound
for paired designs and only meant to show the order of magnitude.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

TASKS = {
    "bilgi": "Bilgi",
    "yanilgi": "Yanılgı",
    "onyargi": "Önyargı",
    "halusinasyon": "Halüsinasyon",
}
FLOOR = {"rastgele", "kumru-2b"}  # below the format floor; they never decide an item
TOP = ("claude-opus-5-5", "claude-fable-5-2")
Z_ALPHA, Z_POWER = 1.959964, 0.841621


def detectable(n: int, p: float = 0.85) -> float:
    """Smallest difference (in points) between two accuracies around ``p`` that ``n``
    items detect with 80% power."""
    return 100 * (Z_ALPHA + Z_POWER) * math.sqrt(2 * p * (1 - p) / n)


def main(run_dir: Path) -> None:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    print(
        "| Görev | Madde | Bütün modellerin bildiği | Opus ile Fable'ın ayrıştığı | "
        "Ayırt edilebilen en küçük fark |"
    )
    print("|---|---|---|---|---|")
    for task, label in TASKS.items():
        scores = {
            name: entry["tasks"][task]["item_scores"]
            for name, entry in summary.items()
            if name not in FLOOR
            and task in entry.get("tasks", {})
            and "item_scores" in entry["tasks"][task]
        }
        shared = sorted(set.intersection(*(set(s) for s in scores.values())))
        everyone = sum(all(s[i] == 1 for s in scores.values()) for i in shared)
        split = sum(scores[TOP[0]][i] != scores[TOP[1]][i] for i in shared)
        print(
            f"| {label} | {len(shared)} | {everyone} (%{100 * everyone / len(shared):.0f}) | "
            f"{split} | {detectable(len(shared)):.0f} puan |".replace(".", ",")
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
