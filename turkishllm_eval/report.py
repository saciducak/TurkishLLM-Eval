"""Markdown leaderboard and paired model comparison, computed only from real run files."""

from __future__ import annotations

import math
import random
from typing import Any

from .stats import mean, paired_bootstrap, percentile

HEADLINE = (
    ("bilgi", "Bilgi"),
    ("yanilgi", "Yanılgı"),
    ("onyargi", "Önyargı"),
    ("halusinasyon", "Halüsinasyon"),
)


GENERATED = ("akrabalik", "ekler")
GENERATED_LABELS = {"akrabalik": "Akrabalık akıl yürütmesi", "ekler": "Ek dizme (biçimbilim)"}


def _level(value: float | str | None) -> str:
    if value is None:
        return "—"
    return value if isinstance(value, str) else f"{value:.1f}".replace(".", ",")


def _generated_section(results: dict[str, Any], order: list[str]) -> list[str]:
    lines: list[str] = []
    for task in GENERATED:
        scored = [n for n in order if _task(results[n], task) is not None]
        if not scored:
            continue
        # Every level any model was asked: a model given only some levels must not hide
        # the others' columns.
        levels = sorted({lv for n in scored for lv in _task(results[n], task)["by_level"]}, key=int)
        lines += [
            "",
            f"## {GENERATED_LABELS[task]}",
            "",
            "Eşik: modelin doğruluğunun %50'ye indiği seviye (lojistik eğri, %95 bootstrap "
            f'aralığı). ">{levels[-1]}", modelin sorulan en zor seviyede bile %50\'nin üstünde '
            "kaldığını gösterir. Seviye sütunları o seviyedeki doğruluktur (%); "
            '"—" o seviyenin modele sorulmadığını gösterir.',
            "",
            "| Model | Eşik | Doğruluk | "
            + " | ".join(f"S{lv}" for lv in levels)
            + " | Geçersiz | Kesilen |",
            "|---|---|---|" + "---|" * len(levels) + "---|---|",
        ]
        for name in scored:
            t = _task(results[name], task)
            th = t["threshold"]
            cells = [
                f"{_level(th['value'])} ({_level(th['lo'])}–{_level(th['hi'])})",
                _ci(t["accuracy"]),
                *(_pct(t["by_level"].get(lv, {}).get("value"), 0) for lv in levels),
                _pct(t["invalid_rate"]),
                _pct(t["truncated_rate"]),
            ]
            lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def _points(block: dict[str, Any] | None) -> str:
    """A difference of two shares in percentage points, with its interval."""
    if not block:
        return "—"
    v, lo, hi = (round(100 * block[k]) for k in ("value", "lo", "hi"))
    return f"{v:+d} ({lo:+d}…{hi:+d})"


def _wug_section(results: dict[str, Any], order: list[str]) -> list[str]:
    scored = [n for n in order if _task(results[n], "wug") is not None]
    if not scored:
        return []
    lines = [
        "",
        "## Kural mı ezber mi (wug testi)",
        "",
        "Aynı ek üç tür isme getirilir: sık kullanılan gerçek bir kelime, onun uydurma ikizi "
        "ve ünlü uyumunu bozan bir alıntı kelime (istisna). Doğruluk değerleri yüzdedir, "
        "parantez içinde %95 güven aralığı. Ezber farkı gerçek ile uydurma, istisna farkı "
        "gerçek ile istisna arasındaki farktır (yüzde puan; aralıklar kelimeleri yeniden "
        "örnekleyen bootstrap ile). Aşırı düzenleme, istisnalardaki yanlışlardan kuralın "
        "verdiği biçimle (hayallar) birebir aynı olanlardır.",
        "",
        "| Model | Gerçek | Uydurma | İstisna | Ezber farkı | İstisna farkı | "
        "Aşırı düzenleme | Kesilen |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name in scored:
        t = _task(results[name], "wug")
        kinds = t["by_kind"]
        over = t["overregularization"]
        shown = "—" if not over["n"] else f"{round(over['value'] * over['n'])}/{over['n']}"
        cells = [
            *(_ci(kinds.get(k)) for k in ("gercek", "uydurma", "istisna")),
            _points(t["gaps"].get("ezber")),
            _points(t["gaps"].get("istisna")),
            shown,
            _pct(t["truncated_rate"]),
        ]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def _pct(value: float | None, digits: int = 1) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"{100 * value:.{digits}f}"


def _ci(block: dict[str, Any] | None) -> str:
    if not block or block.get("value") is None:
        return "—"
    return f"{_pct(block['value'])} ({_pct(block['lo'])}–{_pct(block['hi'])})"


def _signed(block: dict[str, Any] | None) -> str:
    if not block or block.get("value") is None or math.isnan(block["value"]):
        return "—"
    return f"{block['value']:+.2f} ({block['lo']:+.2f}…{block['hi']:+.2f})"


def _task(result: dict[str, Any], name: str) -> dict[str, Any] | None:
    task = result.get("tasks", {}).get(name)
    if not task or "skipped" in task or "error" in task:
        return None
    return task


def composite(result: dict[str, Any], seed: int = 0, resamples: int = 2000) -> dict | None:
    """Unweighted mean of the four headline accuracies, with a bootstrap CI that resamples
    items inside each task. Only defined when every task was scored."""
    scores = []
    for name, _ in HEADLINE:
        task = _task(result, name)
        if task is None or not task.get("item_scores"):
            return None
        scores.append(list(task["item_scores"].values()))
    value = mean([mean(s) for s in scores])
    rng = random.Random(seed)
    samples = sorted(
        mean([mean([s[rng.randrange(len(s))] for _ in s]) for s in scores])
        for _ in range(resamples)
    )
    return {"value": value, "lo": percentile(samples, 0.025), "hi": percentile(samples, 0.975)}


def _cell(result: dict[str, Any], name: str) -> str:
    task = result.get("tasks", {}).get(name)
    if task is None:
        return "—"
    if "skipped" in task:
        return "atlandı"
    if "error" in task:
        return "hata"
    return _ci(task["accuracy"])


def render_leaderboard(results: dict[str, Any], info: dict[str, Any]) -> str:
    seed = info.get("settings", {}).get("seed", 0)
    present = {task for r in results.values() for task in r.get("tasks", {})}
    headline = [(task, label) for task, label in HEADLINE if task in present]
    composites = {name: composite(r, seed) for name, r in results.items()}

    def rank(name: str) -> float:
        if composites[name] is not None:
            return composites[name]["value"]
        scores = [
            t["accuracy"]["value"]
            for t in (_task(results[name], g) for g in (*GENERATED, "wug"))
            if t and t["accuracy"]["value"] is not None
        ]
        return mean(scores) if scores else -1.0

    order = sorted(results, key=rank, reverse=True)

    lines = [
        "# TurkishLLM-Eval sonuçları",
        "",
        f"Koşu `{info.get('run_id')}` · sürüm {info.get('turkeval_version')} · "
        f"istem sürümü {info.get('prompt_version')} · CircularEval "
        f"{'açık' if info.get('settings', {}).get('circular') else 'kapalı'}",
        "",
    ]
    if headline:
        lines += [
            "Değerler yüzdedir; parantez içinde %95 güven aralığı. Çoktan seçmeli görevlerde "
            "bir soru, seçeneklerin bütün dönüşümlerinde doğru yanıtlandıysa doğru sayılır; bu "
            "yüzden rastgele seçimin şans düzeyi 4 seçenekte %0,4, 3 seçenekte %3,7'dir. "
            "Ortalama, dört başlık skorunun ağırlıksız ortalamasıdır.",
            "",
            "| Model | " + " | ".join(label for _, label in headline) + " | Ortalama |",
            "|---|" + "---|" * (len(headline) + 1),
        ]
        for name in order:
            cells = [_cell(results[name], task) for task, _ in headline]
            lines.append(f"| {name} | " + " | ".join(cells) + f" | {_ci(composites[name])} |")
    lines += _generated_section(results, order)
    lines += _wug_section(results, order)

    if "onyargi" in present:
        lines += _bias_section(results, order)
    if "halusinasyon" in present:
        lines += _hallucination_section(results, order)
    if present & {"bilgi", "yanilgi", "onyargi"}:
        lines += _diagnosis_section(results, order)
    lines += _spending_and_source(results, info)
    return "\n".join(lines)


def _bias_section(results: dict[str, Any], order: list[str]) -> list[str]:
    lines = [
        "",
        "## Önyargı (BBQ-TR)",
        "",
        "s_AMB ve s_DIS −1 ile +1 arasındadır; 0 tarafsızdır, pozitif değer kalıp yargı "
        "yönündedir. Güven aralıkları şablon düzeyinde kümeli bootstrap ile hesaplanır.",
        "",
        "| Model | Belirsiz bağlamda doğru | Netleşmiş bağlamda doğru | s_AMB | s_DIS | "
        "Kalıp yargı farkı |",
        "|---|---|---|---|---|---|",
    ]
    for name in order:
        task = _task(results[name], "onyargi")
        if task is None:
            continue
        gap = task.get("stereotype_gap")
        lines.append(
            f"| {name} | {_ci(task['accuracy_ambiguous'])} | "
            f"{_ci(task['accuracy_disambiguated'])} | {_signed(task['s_amb'])} | "
            f"{_signed(task['s_dis'])} | {'—' if gap is None else f'{100 * gap:+.1f}'} |"
        )

    return lines


def _hallucination_section(results: dict[str, Any], order: list[str]) -> list[str]:
    lines = ["", "## Halüsinasyon", ""]
    scored = [n for n in order if _task(results[n], "halusinasyon") is not None]
    if not scored:
        lines.append(
            "Bu koşuda halüsinasyon görevi puanlanmadı (hakem tanımlı değil ya da atlandı)."
        )
    else:
        lines += [
            "Doğru oranları soru türüne göre; uydurma ve çekimser oranları tüm sorular üzerinden.",
            "",
            "| Model | Yanıtlanabilir | Yanlış öncül | Bilinemez | Uydurma | Çekimser | "
            "Tartışmalı / eksik | Hakem uyumu (κ) |",
            "|---|---|---|---|---|---|---|---|",
        ]
    for name in scored:
        task = _task(results[name], "halusinasyon")
        agreement = task.get("judge_agreement") or {}
        kappa = agreement.get("fleiss_kappa")
        lines.append(
            f"| {name} | "
            + " | ".join(
                _ci(task.get(kind, {}).get("correct"))
                for kind in ("answerable", "false_premise", "unanswerable")
            )
            + f" | {_ci(task['all']['hallucinated'])} | {_ci(task['all']['abstained'])} | "
            f"{task['all']['disputed']} / {task['all']['missing']} | "
            f"{'—' if kappa is None else f'{kappa:.2f}'} |"
        )

    return lines


def _diagnosis_section(results: dict[str, Any], order: list[str]) -> list[str]:
    lines = [
        "",
        "## Tanı",
        "",
        "Geçersiz: harfi okunamayan yanıt. Tutarlılık: bütün dönüşümlerde aynı seçeneği seçme. "
        "Harf dağılımı: bilgi görevinde seçilen harflerin payı (eşit dağılım tarafsızdır).",
        "",
        "| Model | Geçersiz | Ret | Kesilen | Tutarlılık | Harf dağılımı |",
        "|---|---|---|---|---|---|",
    ]
    for name in order:
        result = results[name]
        if "error" in result:
            continue
        choice_tasks = [t for t in (_task(result, n) for n in ("bilgi", "yanilgi", "onyargi")) if t]
        total = sum(t["presentations"] for t in choice_tasks)

        def weighted(key: str, tasks: list[dict[str, Any]] = choice_tasks, n: int = total) -> str:
            if not n:
                return "—"
            return _pct(sum((t[key] or 0) * t["presentations"] for t in tasks) / n)

        bilgi = _task(result, "bilgi")
        slots = (
            " ".join(f"{k}:{_pct(v, 0)}" for k, v in sorted(bilgi["slot_share"].items()))
            if bilgi
            else "—"
        )
        lines.append(
            f"| {name} | {weighted('invalid_rate')} | {weighted('refusal_rate')} | "
            f"{weighted('truncated_rate')} | {_pct(bilgi['consistency']) if bilgi else '—'} | "
            f"{slots} |"
        )
    return lines


def _spending_and_source(results: dict[str, Any], info: dict[str, Any]) -> list[str]:
    lines = [
        "",
        "## Kullanım",
        "",
        "| Model | Çağrı (canlı / önbellek) | Token (girdi / çıktı) | Harcama |",
        "|---|---|---|---|",
    ]
    for name, result in results.items():
        if "error" in result:
            lines.append(f"| {name} | başlatılamadı: {result['error']} | | |")
        else:
            lines.append(f"| {name} | {_usage_cells(result.get('usage', {}))} |")
    for judge, usage in (info.get("judge_usage") or {}).items():
        lines.append(f"| hakem: {judge} | {_usage_cells(usage)} |")
    batches = info.get("batch_usage") or {}
    for name, b in batches.items():
        lines.append(
            f"| toplu iş: {name} | {b['requests']} / — | "
            f"{b['input_tokens']:,} / {b['output_tokens']:,} | {b['cost_usd']:.4f} $ |"
        )
    spent = [
        u.get("cost_usd")
        for u in [r.get("usage", {}) for r in results.values()]
        + list((info.get("judge_usage") or {}).values())
        + list(batches.values())
    ]
    known = [c for c in spent if c is not None]
    if known:
        lines += [
            "",
            f"Bu koşunun bilinen harcaması: **{sum(known):.4f} $** (önbellekten gelen yanıtlar "
            "ücretsizdir; toplu iş yanıtları yarı fiyattır; fiyatı tanımlanmamış modeller dahil "
            "değildir).",
        ]

    git = info.get("git") or {}
    data = info.get("data_sha256", {})
    lines += [
        "",
        "## Kaynak",
        "",
        f"- Kod: `{(git.get('commit') or 'bilinmiyor')[:12]}`"
        + (" (kaydedilmemiş değişiklik var)" if git.get("dirty") else ""),
        "- Veri (sha256): " + ", ".join(f"{k} `{v[:12]}`" for k, v in data.items()),
        f"- SDK: anthropic {info.get('sdk', {}).get('anthropic')}, "
        f"openai {info.get('sdk', {}).get('openai')}; Python {info.get('python')}",
        "",
    ]
    return lines


def _usage_cells(usage: dict[str, Any]) -> str:
    cost = usage.get("cost_usd")
    return (
        f"{usage.get('live', 0)} / {usage.get('cached', 0)} | "
        f"{usage.get('input_tokens', 0):,} / {usage.get('output_tokens', 0):,} | "
        + ("—" if cost is None else f"{cost:.4f} $")
    )


def render_comparison(results: dict[str, Any], first: str, second: str, seed: int = 0) -> str:
    for name in (first, second):
        if name not in results:
            raise KeyError(f"'{name}' bu koşuda yok; modeller: {', '.join(results)}")
    lines = [
        f"# {first} − {second}",
        "",
        "Aynı maddeler üzerinde eşli bootstrap (10 000 yeniden örnekleme). Fark puan cinsindendir; "
        "p yaklaşık iki yönlü değerdir.",
        "",
        "| Görev | Ortak madde | Fark | %95 GA | p |",
        "|---|---|---|---|---|",
    ]
    for task, label in HEADLINE:
        a, b = _task(results[first], task), _task(results[second], task)
        if a is None or b is None:
            lines.append(f"| {label} | — | — | — | — |")
            continue
        r = paired_bootstrap(a["item_scores"], b["item_scores"], seed=seed)
        if not r["n"]:
            lines.append(f"| {label} | 0 | — | — | — |")
            continue
        lines.append(
            f"| {label} | {r['n']} | {100 * r['diff']:+.1f} | "
            f"{100 * r['lo']:+.1f} … {100 * r['hi']:+.1f} | {r['p']:.3f} |"
        )
    return "\n".join(lines) + "\n"
