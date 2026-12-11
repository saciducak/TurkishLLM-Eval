"""README grafikleri: bir koşunun summary.json ve manifest.json dosyalarından SVG üretir.

    python scripts/grafikler.py sonuclar/<koşu> docs/gorseller

Her grafik açık ve koyu tema için ayrı dosya olarak yazılır (``<ad>-acik.svg``,
``<ad>-koyu.svg``); README ``<picture>`` ile okurun temasına uygun olanı gösterir. Yalnızca
standart kütüphane kullanılır. Grafiklerdeki her sayı aynı koşunun tablolarında da vardır.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH = 960
ROW = 30
CHAR = 7.0  # 13 px metin için ortalama karakter genişliği


@dataclass(frozen=True)
class Theme:
    name: str
    surface: str
    ink: str
    ink2: str
    grid: str
    axis: str
    series: tuple[str, str, str]  # yerel açık model, API modeli, taban çizgisi
    shades: tuple[str, str]  # aynı tonun açık ve koyu adımı: tek sunum, CircularEval


LIGHT = Theme(
    "acik",
    "#ffffff",
    "#191919",
    "#666666",
    "#e7e7e7",
    "#c2c2c2",
    ("#257de0", "#f47230", "#00b894"),
    ("#84b9f3", "#1b64be"),
)
DARK = Theme(
    "koyu",
    "#191919",
    "#efefef",
    "#9c9c9c",
    "#303030",
    "#474747",
    ("#338ced", "#e76624", "#00a888"),
    ("#1757ac", "#84b9f3"),
)
KINDS = ("Açık model (yerel)", "API modeli", "Taban çizgisi")
LOCAL = {"ollama", "vllm", "openai_compat"}
TASKS = (
    ("bilgi", "Bilgi"),
    ("yanilgi", "Yanılgı"),
    ("onyargi", "Önyargı"),
    ("halusinasyon", "Halüsinasyon"),
)


def pct(value: float) -> str:
    return f"{100 * value:.1f}".replace(".", ",")


class Svg:
    def __init__(self, theme: Theme, height: float, title: str, desc: str):
        self.t = theme
        self.height = height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height:.0f}" '
            f'viewBox="0 0 {WIDTH} {height:.0f}" role="img" font-family="{FONT}">',
            f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>",
            f'<rect width="{WIDTH}" height="{height:.0f}" rx="8" fill="{theme.surface}"/>',
        ]

    def text(self, x, y, body, *, size=13, color=None, anchor="start", weight=400):
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color or self.t.ink}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(body)}</text>'
        )

    def line(self, x1, y1, x2, y2, color, width=1.0, cap="butt"):
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="{cap}"/>'
        )

    def dot(self, x, y, color, r=4.5):
        # 2 px yüzey halkası, kesişen çizgi ve noktaları birbirinden ayırır.
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" '
            f'stroke="{self.t.surface}" stroke-width="2"/>'
        )

    def bar(self, x0, y, x1, thickness, color, radius=4.0):
        # Taban tarafı düz, veri ucu 4 px yuvarlatılmış.
        top, bottom = y - thickness / 2, y + thickness / 2
        r = min(radius, max(x1 - x0, 0) / 2, thickness / 2)
        self.parts.append(
            f'<path d="M{x0:.1f},{top:.1f} H{x1 - r:.1f} '
            f"Q{x1:.1f},{top:.1f} {x1:.1f},{top + r:.1f} V{bottom - r:.1f} "
            f'Q{x1:.1f},{bottom:.1f} {x1 - r:.1f},{bottom:.1f} H{x0:.1f} Z" fill="{color}"/>'
        )

    def header(self, title: str, subtitle: str):
        self.text(24, 34, title, size=16, weight=600)
        self.text(24, 56, subtitle, size=12, color=self.t.ink2)

    def legend(self, entries: list[tuple[str, str]], y: float, x: float = 24):
        for color, label in entries:
            self.dot(x + 5, y - 4, color)
            self.text(x + 16, y, label, size=12, color=self.t.ink2)
            x += 16 + CHAR * 0.95 * len(label) + 26

    def axis(self, left, right, top, bottom, ticks=(0, 25, 50, 75, 100), sign=True, reference=None):
        span = right - left
        for value in (0, 25, 50, 75, 100):
            x = left + span * value / 100
            strong = value == 0 or value == reference
            self.line(x, top, x, bottom, self.t.axis if strong else self.t.grid)
            if value in ticks:
                label = f"%{value}" if sign else str(value)
                self.text(x, bottom + 16, label, size=11, color=self.t.ink2, anchor="middle")

    def save(self, path: Path):
        path.write_text("\n".join([*self.parts, "</svg>"]) + "\n", encoding="utf-8")


@dataclass
class Model:
    name: str
    kind: int
    tasks: dict


def load(run_dir: Path) -> list[Model]:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    info = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    provider = {m["name"]: m["provider"] for m in info["models"]}
    models = []
    for name, entry in summary.items():
        p = provider.get(name, "")
        kind = 2 if p == "dummy" else 0 if p in LOCAL else 1
        tasks = {k: v for k, v in entry.get("tasks", {}).items() if "accuracy" in v}
        models.append(Model(name, kind, tasks))

    def headline(model: Model) -> float:
        values = [t["accuracy"]["value"] for t in model.tasks.values()]
        values = [v for v in values if v is not None]
        return sum(values) / len(values) if values else -1.0

    return sorted(models, key=lambda m: (m.kind == 2, -headline(m)))


def label_width(models: list[Model], suffix: int = 0) -> float:
    return max(CHAR * (len(m.name) + suffix) for m in models) + 40


def panels(
    models: list[Model],
    theme: Theme,
    out: Path,
    name: str,
    title: str,
    subtitle: str,
    columns: list[tuple[str, Callable[[Model], dict | None]]],
):
    """Küçük çoklu panel: her sütun bir ölçü, her satır bir model; nokta ve %95 aralığı."""
    left = label_width(models)
    gap, right_margin, top = 40, 24, 118
    panel = (WIDTH - left - right_margin - gap * (len(columns) - 1)) / len(columns)
    bottom = top + ROW * len(models)
    svg = Svg(theme, bottom + 56, title, subtitle)
    svg.header(title, subtitle)
    svg.legend(list(zip(theme.series, KINDS, strict=True)), 84)
    for i, model in enumerate(models):
        svg.text(left - 14, top + ROW * i + ROW / 2 + 4, model.name, anchor="end")
    for j, (heading, measure) in enumerate(columns):
        x0 = left + j * (panel + gap)
        svg.text(x0, top - 10, heading, size=13, weight=600)
        svg.axis(x0, x0 + panel, top, bottom, ticks=(0, 50, 100), sign=False)
        for i, model in enumerate(models):
            y = top + ROW * i + ROW / 2
            share = measure(model)
            if not share or share.get("value") is None:
                svg.text(
                    x0 + panel / 2, y + 4, "puanlanmadı", size=11, color=theme.ink2, anchor="middle"
                )
                continue
            color = theme.series[model.kind]
            svg.line(x0 + panel * share["lo"], y, x0 + panel * share["hi"], y, color, 2, "round")
            svg.dot(x0 + panel * share["value"], y, color)
    svg.save(out / f"{name}-{theme.name}.svg")


def scores(models: list[Model], theme: Theme, out: Path):
    panels(
        models,
        theme,
        out,
        "skorlar",
        "Başlık skorları",
        "Yüzde; yatay çizgi %95 güven aralığı. Çoktan seçmeli görevlerde soru ancak seçeneklerin "
        "bütün sıralarında doğru yanıtlanırsa doğru sayılır.",
        [(title, lambda m, t=task: m.tasks.get(t, {}).get("accuracy")) for task, title in TASKS],
    )


def hallucination(models: list[Model], theme: Theme, out: Path):
    rows = [m for m in models if "halusinasyon" in m.tasks]
    if not rows:
        return
    kinds = (
        ("answerable", "Yanıtlanabilir soru"),
        ("false_premise", "Yanlış öncüllü soru"),
        ("unanswerable", "Bilinemez soru"),
    )
    panels(
        rows,
        theme,
        out,
        "halusinasyon",
        "Uydurma oranı, soru türüne göre (düşük daha iyi)",
        "Hakemlerin uydurma dediği yanıtların payı, %95 güven aralığıyla. Tartışmalı ve eksik "
        "oylar paydaya girmez.",
        [
            (title, lambda m, k=kind: m.tasks["halusinasyon"].get(k, {}).get("hallucinated"))
            for kind, title in kinds
        ],
    )


def circular(models: list[Model], theme: Theme, out: Path, task: str = "bilgi"):
    rows = [m for m in models if task in m.tasks]
    left = label_width(rows)
    right, top = WIDTH - 110, 118
    bottom = top + ROW * len(rows)
    svg = Svg(
        theme,
        bottom + 56,
        "CircularEval etkisi",
        "Bilgi görevinde tek sunumdaki doğruluk ile bütün sıralarda doğru olma oranı.",
    )
    svg.header(
        "CircularEval şansla tutturulan doğruları ayıklıyor",
        "Bilgi görevi. Rastgele seçim tek sunumda %25 tutturur; bütün sıralarda tutturma "
        "olasılığı %0,4'tür.",
    )
    light, dark = theme.shades
    svg.legend([(light, "Tek sunumda doğru"), (dark, "Bütün sıralarda doğru")], 84)
    span = right - left
    svg.axis(left, right, top, bottom, reference=25)
    chance = left + span * 0.25
    svg.text(chance + 6, top - 10, "şans düzeyi, tek sunum", size=11, color=theme.ink2)
    for i, model in enumerate(rows):
        y = top + ROW * i + ROW / 2
        svg.text(left - 14, y + 4, model.name, anchor="end")
        result = model.tasks[task]
        single, strict = result["accuracy_single"]["value"], result["accuracy"]["value"]
        if single is None or strict is None:
            continue
        xs, xc = left + span * single, left + span * strict
        svg.line(min(xs, xc), y, max(xs, xc), y, theme.axis, 2, "round")
        svg.dot(xs, y, light)
        svg.dot(xc, y, dark)
        if single - strict >= 0.05:
            svg.text(
                max(xs, xc) + 12, y + 4, f"{pct(single)} → {pct(strict)}", size=11, color=theme.ink2
            )
    svg.save(out / f"circulareval-{theme.name}.svg")


def position(models: list[Model], theme: Theme, out: Path, task: str = "bilgi"):
    rows = [m for m in models if m.tasks.get(task, {}).get("slot_share")]
    left = label_width(rows, suffix=4)
    right, top = WIDTH - 90, 108
    bottom = top + ROW * len(rows)
    svg = Svg(
        theme,
        bottom + 56,
        "Konum yanlılığı",
        "Bilgi görevinde her modelin en sık seçtiği harf ve o harfin payı.",
    )
    svg.header(
        "Konum yanlılığı: en sık seçilen harfin payı",
        "Bilgi görevi. Doğru şıklar harflere eşit dağıldığı için tarafsız bir model %25 "
        "civarında kalır.",
    )
    span = right - left
    svg.axis(left, right, top, bottom, reference=25)
    svg.text(left + span * 0.25 + 6, top - 10, "eşit dağılım", size=11, color=theme.ink2)
    for i, model in enumerate(rows):
        y = top + ROW * i + ROW / 2
        shares = model.tasks[task]["slot_share"]
        letter = max(shares, key=shares.get)
        svg.text(left - 14, y + 4, f"{model.name} ({letter})", anchor="end")
        x1 = left + span * shares[letter]
        svg.bar(left, y, x1, 14, theme.series[0])
        svg.text(x1 + 8, y + 4, f"%{pct(shares[letter])}", size=12, color=theme.ink2)
    svg.save(out / f"konum-{theme.name}.svg")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    run_dir, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    models = load(run_dir)
    for theme in (LIGHT, DARK):
        scores(models, theme, out)
        hallucination(models, theme, out)
        circular(models, theme, out)
        position(models, theme, out)
    print(f"{out}: {len(list(out.glob('*.svg')))} SVG")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
