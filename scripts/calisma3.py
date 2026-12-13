"""Çalışma 3'ün ön kayıtlı analizi ve grafiği (docs/CALISMA-3.md, bölüm 5).

    python scripts/calisma3.py sonuclar/<koşu> docs/gorseller > analiz.md

Standart çıktıya Markdown tabloları ve hipotezlerin ön kayıttaki ölçütlere göre durumunu
yazar, ikinci klasöre açık ve koyu temalı SVG grafiği kaydeder. Her sayı koşunun
summary.json, manifest.json ve responses/ kayıtlarından gelir.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from grafikler import CHAR, KINDS, LOCAL, WIDTH, Svg, Theme

from turkishllm_eval.morphology import Root, inflect
from turkishllm_eval.stats import wilson

DATA = Path(__file__).resolve().parent.parent / "turkishllm_eval" / "data" / "wug.jsonl"
KIND_LABELS = {"gercek": "Gerçek kelime", "uydurma": "Uydurma ikiz", "istisna": "İstisna"}
SUFFIX_LABELS = {"pl": "-lAr", "loc": "-DA", "acc": "-(y)I"}
TURKISH_TRAINED = {"kumru-2b", "turkish-gemma-9b-t1"}
ELIGIBLE = 0.5  # gerçek kelimelerde en az bu doğruluk: görevi yapabilen model


def num(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def pct(value: float | None) -> str:
    return "—" if value is None else num(100 * value)


def points(block: dict) -> str:
    v, lo, hi = (round(100 * block[k]) for k in ("value", "lo", "hi"))
    return f"{v:+d} <sub>{lo:+d}…{hi:+d}</sub>"


@dataclass
class Model:
    name: str
    local: bool
    price: dict | None
    score: dict
    records: list[dict]

    @property
    def eligible(self) -> bool:
        return self.score["by_kind"]["gercek"]["value"] >= ELIGIBLE


def load(run_dir: Path) -> list[Model]:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    info = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    specs = {m["name"]: m for m in info["models"]}
    models = []
    for name, entry in summary.items():
        score = entry.get("tasks", {}).get("wug")
        if not score or "items" not in score:
            continue
        path = run_dir / "responses" / name.replace("/", "_") / "wug.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        records = [json.loads(line) for line in lines if line.strip()]
        spec = specs.get(name, {})
        models.append(Model(name, spec.get("provider") in LOCAL, spec.get("price"), score, records))

    # Gerçek kelimelerdeki doğruluğa, sonra uydurma ikizlerdekine göre sırala.
    def order(m: Model) -> tuple[float, float]:
        kinds = m.score["by_kind"]
        return kinds["gercek"]["value"], kinds["uydurma"]["value"]

    return sorted(models, key=order, reverse=True)


def items() -> dict[str, dict]:
    rows = [json.loads(line) for line in DATA.open(encoding="utf-8")]
    return {r["id"]: r for r in rows if "id" in r}


def cell(block: dict) -> str:
    right = round(block["value"] * block["n"])
    interval = f"<sub>{pct(block['lo'])}–{pct(block['hi'])}</sub>"
    return f"{right}/{block['n']} · %{pct(block['value'])} {interval}"


def kinds_table(models: list[Model]) -> list[str]:
    lines = [
        "## Tür başına doğruluk",
        "",
        "Her türde 36 madde (12 kelime × 3 ek). Geçersiz, kesilen ve yanıtsız yanıtlar yanlış "
        "sayılır; küçük yazı %95 Wilson aralığıdır.",
        "",
        "| Model | Gerçek kelime | Uydurma ikiz | İstisna | Kesilen | Geçersiz |",
        "|---|---|---|---|---|---|",
    ]
    for m in models:
        k = m.score["by_kind"]
        lines.append(
            f"| {m.name} | {cell(k['gercek'])} | {cell(k['uydurma'])} | {cell(k['istisna'])} | "
            f"%{pct(m.score['truncated_rate'])} | %{pct(m.score['invalid_rate'])} |"
        )
    return [*lines, ""]


def gaps_table(models: list[Model]) -> list[str]:
    lines = [
        "## Farklar",
        "",
        "Yüzde puan; küçük yazı %95 bootstrap aralığıdır (kelimeler yeniden örneklenir, 2000 "
        "örnek). Görevi yapabilen model: gerçek kelimelerde en az %50 doğru.",
        "",
        "| Model | Görevi yapabiliyor mu | Ezber farkı (gerçek − uydurma) | İstisna farkı "
        "(gerçek − istisna) |",
        "|---|---|---|---|",
    ]
    for m in models:
        g = m.score["gaps"]
        lines.append(
            f"| {m.name} | {'evet' if m.eligible else 'hayır'} | {points(g['ezber'])} | "
            f"{points(g['istisna'])} |"
        )
    return [*lines, ""]


def overregularization(models: list[Model]) -> tuple[list[str], tuple[int, int]]:
    by_id = items()
    lines = [
        "## İstisnalardaki yanlışlar",
        "",
        "Aşırı düzenleme: yanlış yanıtın, kuralın verdiği biçimle (hayallar, saatta, rolu) "
        "birebir aynı olması.",
        "",
        "| Model | İstisnada yanlış | Aşırı düzenleme | Örnekler (doğrusu → yanıt) |",
        "|---|---|---|---|",
    ]
    pooled = [0, 0]
    for m in models:
        over = m.score["overregularization"]
        k = round((over["value"] or 0) * over["n"])
        if m.eligible:
            pooled[0] += k
            pooled[1] += over["n"]
        wrong = [r for r in m.records if r["kind"] == "istisna" and not r["correct"]]
        shown = Counter(
            f"{by_id[r['item_id']]['answer']} → {r['read'] or '(okunamadı)'}" for r in wrong
        )
        examples = ", ".join(text for text, _ in shown.most_common(4)) or "—"
        share = "—" if not over["n"] else f"{k}/{over['n']} · %{pct(over['value'])}"
        lines.append(f"| {m.name} | {over['n']}/36 | {share} | {examples} |")
    return [*lines, ""], (pooled[0], pooled[1])


def hypotheses(models: list[Model], pooled: tuple[int, int]) -> list[str]:
    def status(ok: list[bool]) -> str:
        if not ok:
            return "sınanamadı (uygun model yok)"
        if all(ok):
            return "**destekleniyor**"
        return "**kısmen**" if any(ok) else "**desteklenmiyor**"

    open_ok = {m.name: m.score["gaps"]["ezber"]["lo"] > 0 for m in models if m.local and m.eligible}
    claude = {
        m.name: m.score["by_kind"]["uydurma"]["value"] >= 0.9
        and m.score["gaps"]["ezber"]["hi"] < 0.1
        for m in models
        if not m.local
    }
    exc = {m.name: m.score["gaps"]["istisna"]["lo"] > 0 for m in models if m.eligible}
    k, n = pooled
    lo, hi = wilson(k, n) if n else (None, None)

    def detail(results: dict[str, bool]) -> str:
        return ", ".join(f"{name} {'✓' if ok else '✗'}" for name, ok in results.items()) or "—"

    h4 = "sınanamadı (yanlış yok)" if not n else status([lo > 0.5])
    return [
        "## Hipotezler (ön kayıttaki ölçütlerle)",
        "",
        "| Hipotez | Ölçüt | Durum | Model başına |",
        "|---|---|---|---|",
        f"| H1 ezber | görevi yapabilen her açık modelde ezber farkının alt ucu > 0 | "
        f"{status(list(open_ok.values()))} | {detail(open_ok)} |",
        f"| H2 Claude kuralı biliyor | uydurmada ≥ %90 ve ezber farkının üst ucu < 10 puan | "
        f"{status(list(claude.values()))} | {detail(claude)} |",
        f"| H3 istisna zor | görevi yapabilen her modelde istisna farkının alt ucu > 0 | "
        f"{status(list(exc.values()))} | {detail(exc)} |",
        f"| H4 aşırı düzenleme | birleşik payın Wilson alt ucu > %50 | {h4} | "
        f"{k}/{n} · %{pct(k / n if n else None)} <sub>{pct(lo)}–{pct(hi)}</sub> |",
        "",
    ]


def suffix_table(models: list[Model]) -> list[str]:
    lines = [
        "## Ek türüne göre doğruluk (AS4, betimleyici)",
        "",
        "Her hücrede 12 madde. Sıra: gerçek / uydurma / istisna.",
        "",
        "| Model | " + " | ".join(SUFFIX_LABELS.values()) + " |",
        "|---|" + "---|" * len(SUFFIX_LABELS),
    ]
    for m in models:
        cells = []
        for suffix in SUFFIX_LABELS:
            parts = []
            for kind in KIND_LABELS:
                b = m.score["by_suffix"][kind][suffix]
                parts.append(str(round(b["value"] * b["n"])))
            cells.append(" / ".join(parts))
        lines.append(f"| {m.name} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def profile_table(models: list[Model]) -> list[str]:
    lines = [
        "## Türkçe için eğitilmiş modeller (AS3, betimleyici)",
        "",
        "| Model | Türkçe için eğitilmiş | Gerçek | Uydurma | İstisna |",
        "|---|---|---|---|---|",
    ]
    for m in [m for m in models if m.local]:
        k = m.score["by_kind"]
        lines.append(
            f"| {m.name} | {'evet' if m.name in TURKISH_TRAINED else 'hayır'} | "
            f"%{pct(k['gercek']['value'])} | %{pct(k['uydurma']['value'])} | "
            f"%{pct(k['istisna']['value'])} |"
        )
    return [*lines, ""]


def finished_table(models: list[Model]) -> list[str]:
    rows = []
    for m in models:
        if not m.score["truncated_rate"]:
            continue
        f = m.score["by_kind_finished"]
        rows.append(
            f"| {m.name} | %{pct(m.score['truncated_rate'])} | "
            + " | ".join(
                f"{round((f[k]['value'] or 0) * f[k]['n'])}/{f[k]['n']}" for k in KIND_LABELS
            )
            + " |"
        )
    if not rows:
        return []
    return [
        "## Kesilmeyen yanıtlarda doğruluk (ikincil)",
        "",
        "Yalnızca token sınırından önce biten yanıtlar. Birincil sonuçların yerine geçmez.",
        "",
        "| Model | Kesilen | Gerçek | Uydurma | İstisna |",
        "|---|---|---|---|---|",
        *rows,
        "",
    ]


def errors_table(models: list[Model]) -> list[str]:
    by_id = items()
    lines = [
        "## Gerçek kelime ve uydurma ikizdeki yanlışlardan örnekler",
        "",
        "| Model | Gerçek kelimede | Uydurma ikizde |",
        "|---|---|---|",
    ]
    for m in models:
        cells = []
        for kind in ("gercek", "uydurma"):
            wrong = [r for r in m.records if r["kind"] == kind and not r["correct"]]
            shown = Counter(
                f"{by_id[r['item_id']]['answer']} → {r['read'] or '(okunamadı)'}" for r in wrong
            )
            cells.append(", ".join(t for t, _ in shown.most_common(4)) or "—")
        lines.append(f"| {m.name} | {cells[0]} | {cells[1]} |")
    return [*lines, ""]


BACK = set("aıou")


def last_vowel(word: str) -> str:
    return next(ch for ch in reversed(word) if ch in "aeıioöuü")


def analogy_table(models: list[Model]) -> list[str]:
    """Keşfedici: kalın ünlülü gerçek ve uydurma kelimeleri istisna gibi (ince ekle) çekmek.

    -al ile biten kelimeler (masal, fadal …) istisnalarla (hayal, sinyal …) aynı biçimde
    biter. Model kuralı değil benzerliği kullanıyorsa onlara istisnalar gibi ince ek getirir.
    Ön kayıtta yoktur: yerel modellerin yanıtları görüldükten sonra eklendi.
    """
    by_id = items()
    groups = {"al": "-al ile biten (18 madde)", "other": "öbür kalın ünlülü (24 madde)"}
    lines = [
        "## İstisna gibi çekme (keşfedici, ön kayıtta yok)",
        "",
        "Kalın ünlülü gerçek kelime ve uydurma ikizlerde, yanıtın istisnaların aldığı ince "
        "ekli biçimle (fadal → *fadalde*, çakal → *çakalde*) birebir aynı olduğu maddeler. "
        "-al ile biten 6 kelime istisnalarla (hayal, sinyal, festival …) aynı biçimde biter.",
        "",
        "| Model | " + " | ".join(groups.values()) + " | Örnekler |",
        "|---|---|---|---|",
    ]
    pooled = {g: [0, 0] for g in groups}
    for m in models:
        counts = {g: [0, 0] for g in groups}
        shown = []
        for r in m.records:
            item = by_id[r["item_id"]]
            if r["kind"] == "istisna" or last_vowel(item["root"]) not in BACK:
                continue
            group = "al" if item["root"].endswith("al") else "other"
            front = inflect(Root(item["root"], harmony="e"), [item["suffix"]])
            hit = r["read"] == front
            counts[group][0] += hit
            counts[group][1] += 1
            if hit:
                shown.append(f"*{front}*")
        for g in groups:
            if m.eligible:
                pooled[g][0] += counts[g][0]
                pooled[g][1] += counts[g][1]
        cells = " | ".join(f"{k}/{n}" for k, n in counts.values())
        lines.append(f"| {m.name} | {cells} | {', '.join(shown[:4]) or '—'} |")
    summary = []
    for g, (k, n) in pooled.items():
        lo, hi = wilson(k, n)
        summary.append(
            f"{groups[g].split(' (')[0]}: {k}/{n} · %{pct(k / n)} <sub>{pct(lo)}–{pct(hi)}</sub>"
        )
    lines += ["", "Görevi yapabilen modeller birlikte: " + "; ".join(summary) + ".", ""]
    return lines


def cost_table(models: list[Model]) -> list[str]:
    rows = []
    for m in [m for m in models if m.price]:
        tin = sum(r.get("input_tokens") or 0 for r in m.records)
        tout = sum(r.get("output_tokens") or 0 for r in m.records)
        batch = (tin * m.price["input"] + tout * m.price["output"]) / 1e6 / 2
        rows.append(f"| {m.name} | {round(tout / len(m.records))} | {num(batch, 3)} $ |")
    if not rows:
        return []
    return [
        "## Maliyet",
        "",
        "Toplu iş fiyatıyla (liste fiyatının yarısı).",
        "",
        "| Model | Madde başına çıktı tokenı | 108 madde |",
        "|---|---|---|",
        *rows,
        "",
    ]


def profile_chart(models: list[Model], theme: Theme, out: Path):
    """One row per model, one panel per kind of word: the model's profile at a glance."""
    left = max(CHAR * len(m.name) for m in models) + 40
    gap, top, row = 48, 118, 30
    pw = (WIDTH - left - 40 - gap * (len(KIND_LABELS) - 1)) / len(KIND_LABELS)
    bottom = top + row * len(models)
    title = "Kural mı ezber mi: kelime türüne göre doğruluk"
    subtitle = (
        "Her türde 36 madde; nokta doğruluk, çizgi %95 Wilson aralığı. Uydurma ikiz yalnızca "
        "kuralla, istisna yalnızca kelime bilgisiyle çözülür."
    )
    svg = Svg(theme, bottom + 56, title, subtitle)
    svg.header(title, subtitle)
    svg.legend(list(zip(theme.series[:2], KINDS[:2], strict=True)), 84)
    for i, m in enumerate(models):
        svg.text(left - 14, top + row * i + row / 2 + 4, m.name, anchor="end")
    for j, (kind, label) in enumerate(KIND_LABELS.items()):
        x0 = left + j * (pw + gap)
        svg.text(x0, top - 10, label, size=12, weight=600)
        for value in (0, 50, 100):
            x = x0 + pw * value / 100
            svg.line(x, top, x, bottom, theme.axis if value == 0 else theme.grid)
            svg.text(x, bottom + 16, str(value), size=10, color=theme.ink2, anchor="middle")
        for i, m in enumerate(models):
            b = m.score["by_kind"][kind]
            y = top + row * i + row / 2
            color = theme.series[0 if m.local else 1]
            svg.line(x0 + pw * b["lo"], y, x0 + pw * b["hi"], y, color, 2, "round")
            svg.dot(x0 + pw * b["value"], y, color)
    svg.save(out / f"wug-profil-{theme.name}.svg")


def main(argv: list[str]) -> int:
    from grafikler import DARK, LIGHT

    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    run_dir, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    models = load(run_dir)
    over, pooled = overregularization(models)
    lines = [
        *kinds_table(models),
        *gaps_table(models),
        *hypotheses(models, pooled),
        *over,
        *errors_table(models),
        *analogy_table(models),
        *suffix_table(models),
        *profile_table(models),
        *finished_table(models),
        *cost_table(models),
    ]
    print("\n".join(lines))
    for theme in (LIGHT, DARK):
        profile_chart(models, theme, out)
    print(f"<!-- {out}: grafikler yazıldı -->")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
