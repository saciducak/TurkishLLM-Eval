"""Çalışma 2'nin ön kayıtlı analizi ve grafikleri (docs/CALISMA-2.md, bölüm 5).

    python scripts/calisma2.py sonuclar/<koşu> docs/gorseller > analiz.md

Standart çıktıya Markdown tabloları yazar, ikinci klasöre açık ve koyu temalı SVG
grafikleri kaydeder. Her sayı koşunun summary.json, manifest.json ve responses/ kayıtlarından
yeniden hesaplanır; yalnızca standart kütüphane ve paketin kendi puanlama kodu kullanılır.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from grafikler import CHAR, DARK, LIGHT, LOCAL, WIDTH, Svg, Theme

from turkishllm_eval.generated import _fit_logistic
from turkishllm_eval.stats import wilson

TASKS = {"ekler": "Ek çekimi", "akrabalik": "Akrabalık"}
DATA = Path(__file__).resolve().parent.parent / "turkishllm_eval" / "data"
KINDS = ("Açık model (yerel)", "API modeli")


def num(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def pct(value: float | None) -> str:
    return "—" if value is None else num(100 * value)


def count(value: float) -> str:
    """Thousands with a dot, as Turkish writes them: 1.130."""
    return f"{value:,.0f}".replace(",", ".")


def level_of(item_id: str) -> int:
    return int(item_id.split("-")[1])


@dataclass
class Model:
    name: str
    local: bool
    price: dict | None
    tasks: dict  # task -> summary entry
    records: dict  # task -> list of response records


def load(run_dir: Path) -> list[Model]:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    info = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    specs = {m["name"]: m for m in info["models"]}
    models = []
    for name, entry in summary.items():
        spec = specs.get(name, {})
        tasks = {t: v for t, v in entry.get("tasks", {}).items() if t in TASKS and "items" in v}
        if not tasks:
            continue
        records = {}
        for task in tasks:
            path = run_dir / "responses" / name.replace("/", "_") / f"{task}.jsonl"
            if path.is_file():
                lines = path.read_text(encoding="utf-8").splitlines()
                records[task] = [json.loads(line) for line in lines if line.strip()]
        models.append(Model(name, spec.get("provider") in LOCAL, spec.get("price"), tasks, records))
    return models


def rank_key(task: str):
    """Sort by threshold (bounds at their edge), then by accuracy."""

    def key(model: Model) -> tuple[float, float]:
        t = model.tasks[task]["threshold"]
        value = t["value"]
        if isinstance(value, str):
            edge = float(value[1:].replace(",", "."))
            value = edge + 0.5 if value.startswith(">") else edge - 0.5
        return (-(value if value is not None else -99), -model.tasks[task]["accuracy"]["value"])

    return key


def bound(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return num(value)


# ---------------------------------------------------------------- statistics


def slope_interval(points: list[tuple[int, int]], seed: int = 0, resamples: int = 1000):
    """Logistic slope with a stratified bootstrap 95% interval (H1)."""
    by_level: dict[int, list[int]] = defaultdict(list)
    for x, y in points:
        by_level[x].append(y)
    if len({y for _, y in points}) < 2:
        return None
    rng = random.Random(seed)
    slopes = sorted(
        _fit_logistic([(x, ys[rng.randrange(len(ys))]) for x, ys in by_level.items() for _ in ys])[
            1
        ]
        for _ in range(resamples)
    )
    return _fit_logistic(points)[1], slopes[int(0.025 * resamples)], slopes[int(0.975 * resamples)]


def exact_mcnemar(b: int, c: int) -> float:
    """Two-sided exact McNemar p value: binomial test of b against b + c at 1/2."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2**n
    return min(1.0, 2 * tail)


def holm(pvalues: list[float]) -> list[float]:
    order = sorted(range(len(pvalues)), key=pvalues.__getitem__)
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(pvalues) - rank) * pvalues[i])
        adjusted[i] = min(1.0, running)
    return adjusted


# ---------------------------------------------------------------- tables


def thresholds_table(models: list[Model]) -> list[str]:
    lines = []
    for task, label in TASKS.items():
        rows = sorted([m for m in models if task in m.tasks], key=rank_key(task))
        if not rows:
            continue
        lines += [
            f"### {label}",
            "",
            "| Model | %50 eşiği (%95 GA) | Doğruluk | Eğim (%95 GA) | Madde | Geçersiz | Kesik |",
            "|---|---|---|---|---|---|---|",
        ]
        for m in rows:
            s = m.tasks[task]
            t = s["threshold"]
            points = [(level_of(i), int(v)) for i, v in s["item_scores"].items()]
            slope = slope_interval(points)
            slope_text = (
                "—"
                if slope is None
                else f"{num(slope[0], 2)} ({num(slope[1], 2)}…{num(slope[2], 2)})"
            )
            acc = s["accuracy"]
            lines.append(
                f"| {m.name} | {bound(t['value'])} ({bound(t['lo'])}–{bound(t['hi'])}) | "
                f"%{pct(acc['value'])} ({pct(acc['lo'])}–{pct(acc['hi'])}) | {slope_text} | "
                f"{s['items']} | %{pct(s['invalid_rate'])} | %{pct(s['truncated_rate'])} |"
            )
        lines.append("")
    return lines


def chance_table() -> list[str]:
    """Kinship: the share of the most frequent answer at each level, i.e. what always
    giving one fixed term would score."""
    rows = [json.loads(line) for line in (DATA / "akrabalik.jsonl").open(encoding="utf-8")]
    rows = [r for r in rows if "id" in r]
    by_level: dict[int, Counter] = defaultdict(Counter)
    for r in rows:
        by_level[r["level"]][r["answer"]] += 1
    cells = [
        f"S{lv}: %{pct(c.most_common(1)[0][1] / sum(c.values()))}"
        for lv, c in sorted(by_level.items())
    ]
    return [
        "Akrabalıkta hep aynı terimi söyleyen bir modelin seviye başına en yüksek skoru: "
        + ", ".join(cells)
        + ".",
        "",
    ]


def pairs_table(models: list[Model]) -> list[str]:
    lines = []
    for task, label in TASKS.items():
        rows = [m for m in models if task in m.tasks]
        pairs = []
        for i, a in enumerate(rows):
            for b in rows[i + 1 :]:
                sa, sb = a.tasks[task]["item_scores"], b.tasks[task]["item_scores"]
                shared = sorted(set(sa) & set(sb))
                if not shared:
                    continue
                only_a = sum(sa[k] == 1 and sb[k] == 0 for k in shared)
                only_b = sum(sa[k] == 0 and sb[k] == 1 for k in shared)
                pairs.append((a.name, b.name, len(shared), only_a, only_b))
        if not pairs:
            continue
        adjusted = holm([exact_mcnemar(p[3], p[4]) for p in pairs])
        lines += [
            f"### {label}: model çiftleri (kesin McNemar, Holm düzeltmeli)",
            "",
            "| A | B | Ortak madde | Yalnız A doğru | Yalnız B doğru | p (Holm) |",
            "|---|---|---|---|---|---|",
        ]
        for (a, b, n, x, y), p in sorted(zip(pairs, adjusted, strict=True), key=lambda r: r[1]):
            mark = " *" if p < 0.05 else ""
            shown = "<0,001" if p < 0.001 else num(p, 3)
            lines.append(f"| {a} | {b} | {n} | {x} | {y} | {shown}{mark} |")
        lines += ["", "`*`: aile bazında %5 düzeyinde anlamlı.", ""]
    return lines


def rules_table(models: list[Model]) -> list[str]:
    rows = [json.loads(line) for line in (DATA / "ekler.jsonl").open(encoding="utf-8")]
    rules_of = {r["id"]: r.get("rules", []) for r in rows if "id" in r}
    rules = sorted({rule for rs in rules_of.values() for rule in rs})
    present = [m for m in models if "ekler" in m.tasks]
    if not present or not rules:
        return []
    counts = {rule: sum(rule in rs for rs in rules_of.values()) for rule in rules}
    lines = [
        "### Ek çekimi: ses kuralına göre hata oranı",
        "",
        "Hücre: kuralın işlediği maddelerde yanlış yanıt yüzdesi. Bir maddede birden çok kural "
        "işleyebilir; bu bir nedensellik ölçüsü değil, hataların nerede yoğunlaştığının "
        "betimlemesidir.",
        "",
        "| Model | " + " | ".join(f"{r} (n={counts[r]})" for r in rules) + " |",
        "|---|" + "---|" * len(rules),
    ]
    for m in sorted(present, key=rank_key("ekler")):
        scores = m.tasks["ekler"]["item_scores"]
        cells = []
        for rule in rules:
            ids = [i for i in scores if rule in rules_of.get(i, [])]
            wrong = sum(scores[i] == 0 for i in ids)
            cells.append(f"{pct(wrong / len(ids))}" if ids else "—")
        lines.append(f"| {m.name} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def kinds_table(models: list[Model]) -> list[str]:
    rows = [json.loads(line) for line in (DATA / "ekler.jsonl").open(encoding="utf-8")]
    kind_of = {r["id"]: r["kind"] for r in rows if "kind" in r}
    kinds = sorted(set(kind_of.values()))
    present = [m for m in models if "ekler" in m.tasks]
    if not present or not kinds:
        return []
    counts = Counter(kind_of.values())
    lines = [
        "### Ek çekimi: kök türüne göre hata oranı",
        "",
        "Hücre: o türden köklerle kurulan maddelerde yanlış yanıt yüzdesi.",
        "",
        "| Model | " + " | ".join(f"{k} (n={counts[k]})" for k in kinds) + " |",
        "|---|" + "---|" * len(kinds),
    ]
    for m in sorted(present, key=rank_key("ekler")):
        scores = m.tasks["ekler"]["item_scores"]
        cells = []
        for kind in kinds:
            ids = [i for i in scores if kind_of.get(i) == kind]
            cells.append(pct(sum(scores[i] == 0 for i in ids) / len(ids)) if ids else "—")
        lines.append(f"| {m.name} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def cost_table(models: list[Model]) -> list[str]:
    lines = [
        "### Düşünme maliyeti",
        "",
        "Madde başına ortalama çıktı tokenı (düşünme dahil) ve liste fiyatıyla doğru yanıt "
        "başına maliyet. Toplu iş (Batches API) bu maliyeti yarıya indirir.",
        "",
        "| Model | Görev | Çıktı tokenı / madde | En kolay seviye | En zor seviye | "
        "Doğru yanıt başına |",
        "|---|---|---|---|---|---|",
    ]
    for task in TASKS:
        for m in [m for m in models if task in m.records]:
            recs = [r for r in m.records[task] if "response" in r]
            if not recs:
                continue
            outs = [r.get("output_tokens") or 0 for r in recs]
            by_level: dict[int, list[int]] = defaultdict(list)
            for r in recs:
                by_level[r["level"]].append(r.get("output_tokens") or 0)
            lo, hi = min(by_level), max(by_level)
            correct = sum(r["correct"] for r in recs)
            if m.price:
                spent = sum(
                    ((r.get("input_tokens") or 0) * m.price["input"] + o * m.price["output"]) / 1e6
                    for r, o in zip(recs, outs, strict=True)
                )
                per = f"{num(1000 * spent / correct, 2)} $ / 1000" if correct else "—"
            else:
                per = "yerel"
            lines.append(
                f"| {m.name} | {TASKS[task]} | {count(sum(outs) / len(outs))} | "
                f"S{lo}: {count(sum(by_level[lo]) / len(by_level[lo]))} | "
                f"S{hi}: {count(sum(by_level[hi]) / len(by_level[hi]))} | {per} |"
            )
    return [*lines, ""]


def truncation_table(models: list[Model]) -> list[str]:
    """Exploratory, not preregistered: does the token limit explain a model's score?

    Accuracy among the answers that finished is an optimistic bound for the truncated
    ones, because the easier items are the ones that tend to finish.
    """
    rows = []
    for task, label in TASKS.items():
        for m in [m for m in models if task in m.records]:
            recs = [r for r in m.records[task] if "response" in r]
            cut = [r for r in recs if r.get("finish") == "length"]
            if not cut:
                continue
            done = [r for r in recs if r.get("finish") != "length"]
            right = sum(r["correct"] for r in done)
            lo, hi = wilson(right, len(done)) if done else (None, None)
            last = max((r["level"] for r in done), default=None)
            rows.append(
                f"| {m.name} | {label} | {len(cut)}/{len(recs)} | "
                f"{right}/{len(done)} · %{pct(right / len(done) if done else None)} "
                f"<sub>{pct(lo)}–{pct(hi)}</sub> | {'—' if last is None else f'S{last}'} |"
            )
    if not rows:
        return []
    return [
        "### Token sınırı: kesilmeyen yanıtlarda doğruluk (keşfedici)",
        "",
        "Ön kayıtta yoktur. Kesilen yanıtlar yanlış sayılır; bu tablo, kesilmeyen yanıtların "
        "doğruluğunu gösterir. Kolay maddeler daha sık tamamlandığı için bu oran, kesilen "
        "maddelerde beklenecek doğruluğun iyimser bir üst tahminidir.",
        "",
        "| Model | Görev | Kesilen | Kesilmeyenlerde doğru | Tamamlanan en zor seviye |",
        "|---|---|---|---|---|",
        *rows,
        "",
    ]


# ---------------------------------------------------------------- charts


def curves(models: list[Model], task: str, theme: Theme, out: Path):
    """Small multiples: accuracy by level with Wilson intervals and the fitted curve."""
    rows = sorted([m for m in models if task in m.tasks], key=rank_key(task))
    if not rows:
        return
    levels = sorted({level_of(i) for m in rows for i in m.tasks[task]["item_scores"]})
    lo, hi = levels[0], levels[-1]
    cols = 4
    gap_x, gap_y, left, top = 28, 56, 52, 118
    pw = (WIDTH - left - 24 - gap_x * (cols - 1)) / cols
    ph = 120
    nrows = math.ceil(len(rows) / cols)
    height = top + nrows * (ph + gap_y) + 8
    label = TASKS[task]
    title = f"{label}: zorluk eğrileri"
    subtitle = (
        "Seviye başına doğruluk (nokta, %95 Wilson aralığı) ve uydurulan lojistik eğri. "
        "Kesikli çizgi %50 eşiği."
    )
    svg = Svg(theme, height, title, subtitle)
    svg.header(title, subtitle)
    svg.legend(list(zip(theme.series[:2], KINDS, strict=True)), 84)
    for k, m in enumerate(rows):
        r, c = divmod(k, cols)
        x0, y0 = left + c * (pw + gap_x), top + r * (ph + gap_y)
        color = theme.series[0 if m.local else 1]

        def sx(level: float, x0=x0) -> float:
            return x0 + pw * (level - lo) / (hi - lo or 1)

        def sy(share: float, y0=y0) -> float:
            return y0 + ph * (1 - share)

        svg.text(x0, y0 - 12, m.name, size=12, weight=600)
        for share in (0, 0.5, 1):
            svg.line(x0, sy(share), x0 + pw, sy(share), theme.axis if share == 0 else theme.grid)
            if c == 0:
                svg.text(
                    x0 - 8,
                    sy(share) + 4,
                    f"%{int(share * 100)}",
                    size=10,
                    color=theme.ink2,
                    anchor="end",
                )
        for level in (lo, hi):
            svg.text(
                sx(level), y0 + ph + 16, f"S{level}", size=10, color=theme.ink2, anchor="middle"
            )
        s = m.tasks[task]
        points = [(level_of(i), int(v)) for i, v in s["item_scores"].items()]
        if len({y for _, y in points}) == 2:
            a, b = _fit_logistic(points)
            seen = sorted({x for x, _ in points})
            steps = [seen[0] + (seen[-1] - seen[0]) * t / 40 for t in range(41)]
            path = " ".join(
                f"{'M' if j == 0 else 'L'}{sx(x):.1f},{sy(1 / (1 + math.exp(-(a + b * x)))):.1f}"
                for j, x in enumerate(steps)
            )
            svg.parts.append(
                f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2" '
                f'stroke-opacity="0.55"/>'
            )
        value = s["threshold"]["value"]
        if isinstance(value, (int, float)) and lo <= value <= hi:
            svg.parts.append(
                f'<line x1="{sx(value):.1f}" y1="{y0:.1f}" x2="{sx(value):.1f}" '
                f'y2="{y0 + ph:.1f}" stroke="{theme.ink2}" stroke-dasharray="3 3"/>'
            )
        for level_text, rate in s["by_level"].items():
            level = int(level_text)
            if rate["value"] is None:
                continue
            svg.line(sx(level), sy(rate["lo"]), sx(level), sy(rate["hi"]), color, 1.5, "round")
            svg.dot(sx(level), sy(rate["value"]), color, r=3.5)
        svg.text(x0 + pw, y0 - 12, f"eşik {bound(value)}", size=11, color=theme.ink2, anchor="end")
    svg.save(out / f"egri-{task}-{theme.name}.svg")


def thresholds_chart(models: list[Model], theme: Theme, out: Path):
    """One row per model and task: the 50% threshold with its bootstrap interval."""
    tasks = [t for t in TASKS if any(t in m.tasks for m in models)]
    if not tasks:
        return
    names = sorted({m.name for m in models}, key=lambda n: n)
    order = sorted([m for m in models if tasks[0] in m.tasks], key=rank_key(tasks[0]))
    names = [m.name for m in order] + [n for n in names if n not in {m.name for m in order}]
    left = max(CHAR * len(n) for n in names) + 40
    gap, top, row = 64, 118, 30
    pw = (WIDTH - left - 24 - gap * (len(tasks) - 1)) / len(tasks)
    bottom = top + row * len(names)
    title = "Yüzde 50 eşiği: modelin yarı yarıya başardığı zorluk"
    subtitle = (
        "Nokta lojistik eğrinin %50'yi kestiği seviye, çizgi %95 bootstrap aralığı. "
        "Ok: model ölçülen aralığın dışında kaldı."
    )
    svg = Svg(theme, bottom + 56, title, subtitle)
    svg.header(title, subtitle)
    svg.legend(list(zip(theme.series[:2], KINDS, strict=True)), 84)
    by_name = {m.name: m for m in models}
    for i, name in enumerate(names):
        svg.text(left - 14, top + row * i + row / 2 + 4, name, anchor="end")
    for j, task in enumerate(tasks):
        x0 = left + j * (pw + gap)
        rows = [m for m in models if task in m.tasks]
        lo, hi = rows[0].tasks[task]["threshold"]["range"]
        for m in rows:
            a, b = m.tasks[task]["threshold"]["range"]
            lo, hi = min(lo, a), max(hi, b)

        pad = 0.9  # room inside the panel for the out-of-range arrows

        def sx(level: float, x0=x0, lo=lo, hi=hi, pad=pad) -> float:
            return x0 + pw * (level - lo + pad) / (hi - lo + 2 * pad)

        def place(value, lo=lo, hi=hi) -> float:
            if isinstance(value, str):
                return hi + 0.55 if value.startswith(">") else lo - 0.55
            return min(max(value, lo - 0.55), hi + 0.55)

        svg.text(x0, top - 10, TASKS[task], size=13, weight=600)
        for level in range(lo, hi + 1):
            strong = level in (lo, hi)
            svg.line(sx(level), top, sx(level), bottom, theme.axis if strong else theme.grid)
            if level in (lo, hi) or (hi - lo <= 10) or level % 2 == 0:
                svg.text(
                    sx(level), bottom + 16, str(level), size=11, color=theme.ink2, anchor="middle"
                )
        for i, name in enumerate(names):
            m = by_name.get(name)
            y = top + row * i + row / 2
            if m is None or task not in m.tasks:
                svg.text(
                    x0 + pw / 2, y + 4, "sorulmadı", size=11, color=theme.ink2, anchor="middle"
                )
                continue
            t = m.tasks[task]["threshold"]
            color = theme.series[0 if m.local else 1]
            if t["lo"] is not None and t["hi"] is not None:
                svg.line(sx(place(t["lo"])), y, sx(place(t["hi"])), y, color, 2, "round")
            value = t["value"]
            if value is None:
                continue
            x = sx(place(value))
            if isinstance(value, str):
                d = 1 if value.startswith(">") else -1
                svg.parts.append(
                    f'<path d="M{x - 5 * d:.1f},{y - 5:.1f} L{x + 3 * d:.1f},{y:.1f} '
                    f'L{x - 5 * d:.1f},{y + 5:.1f} Z" fill="{color}"/>'
                )
                svg.text(
                    x - 10 * d,
                    y - 8,
                    value,
                    size=10,
                    color=theme.ink2,
                    anchor="end" if d == 1 else "start",
                )
            else:
                svg.dot(x, y, color)
    svg.save(out / f"esik-{theme.name}.svg")


KIND_ORDER = (
    ("yumuşamayan", "Yumuşamayan"),
    ("ünlüyle biten", "Ünlüyle biten"),
    ("ünlü düşmesi", "Ünlü düşmesi"),
    ("yumuşayan", "Yumuşayan"),
    ("ikizleşen", "İkizleşen"),
    ("alıntı", "Alıntı (ince uyum)"),
)


def kinds_chart(models: list[Model], theme: Theme, out: Path):
    """Morphology accuracy by root kind: one row per model, one panel per kind."""
    rows = sorted([m for m in models if "ekler" in m.tasks], key=rank_key("ekler"))
    if not rows:
        return
    data = [json.loads(line) for line in (DATA / "ekler.jsonl").open(encoding="utf-8")]
    kind_of = {r["id"]: r["kind"] for r in data if "kind" in r}
    left = max(CHAR * len(m.name) for m in rows) + 40
    gap, top, row = 18, 118, 30
    pw = (WIDTH - left - 24 - gap * (len(KIND_ORDER) - 1)) / len(KIND_ORDER)
    bottom = top + row * len(rows)
    title = "Ek çekimi: kök türüne göre doğruluk"
    subtitle = (
        "Her türden 11 madde; nokta doğruluk, çizgi %95 Wilson aralığı. Alıntı kökler "
        "(saat, kabul, rol) kalın ünlülü olsa da ince ünlülü ek alır."
    )
    svg = Svg(theme, bottom + 56, title, subtitle)
    svg.header(title, subtitle)
    svg.legend(list(zip(theme.series[:2], KINDS, strict=True)), 84)
    for i, m in enumerate(rows):
        svg.text(left - 14, top + row * i + row / 2 + 4, m.name, anchor="end")
    for j, (kind, label) in enumerate(KIND_ORDER):
        x0 = left + j * (pw + gap)
        svg.text(x0, top - 10, label, size=12, weight=600)
        for value in (0, 50, 100):
            x = x0 + pw * value / 100
            svg.line(x, top, x, bottom, theme.axis if value == 0 else theme.grid)
            svg.text(x, bottom + 16, str(value), size=10, color=theme.ink2, anchor="middle")
        for i, m in enumerate(rows):
            scores = m.tasks["ekler"]["item_scores"]
            ids = [k for k in scores if kind_of.get(k) == kind]
            if not ids:
                continue
            right = sum(scores[k] == 1 for k in ids)
            lo, hi = wilson(right, len(ids))
            y = top + row * i + row / 2
            color = theme.series[0 if m.local else 1]
            svg.line(x0 + pw * lo, y, x0 + pw * hi, y, color, 2, "round")
            svg.dot(x0 + pw * right / len(ids), y, color)
    svg.save(out / f"kok-turu-{theme.name}.svg")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    run_dir, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    models = load(run_dir)
    lines = [
        "## Eşikler ve eğimler",
        "",
        *thresholds_table(models),
        *chance_table(),
        *pairs_table(models),
        *rules_table(models),
        *kinds_table(models),
        *cost_table(models),
        *truncation_table(models),
    ]
    print("\n".join(lines))
    for theme in (LIGHT, DARK):
        for task in TASKS:
            curves(models, task, theme, out)
        thresholds_chart(models, theme, out)
        kinds_chart(models, theme, out)
    print(f"<!-- {out}: grafikler yazıldı -->")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
