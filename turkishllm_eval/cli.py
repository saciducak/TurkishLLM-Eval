"""Command line: ``turkeval run | report | verify | compare | tasks | models | generate |
label-sheet | judge-agreement``."""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .config import TASK_NAMES, ConfigError, ModelSpec, load_config
from .datasets import fingerprints, load_task
from .judge import LABELS
from .providers import PRESETS, FatalProviderError, list_models
from .report import render_comparison, render_leaderboard
from .stats import cohen_kappa
from .verify import VerificationError, verify


def load_env_file(path: Path) -> None:
    """Export ``KEY=value`` lines of a local ``.env``; the shell's own variables win.

    Empty values are skipped so that a blank ``ANTHROPIC_API_KEY=`` does not hide an
    ``ant auth login`` session.
    """
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip().removeprefix("export ")
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if key and value:
            os.environ.setdefault(key, value)


def _load_run(run_dir: Path) -> tuple[dict, dict]:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    info = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    return summary, info


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    if args.model:
        unknown = set(args.model) - {m.name for m in cfg.models}
        if unknown:
            raise ConfigError(f"Yapılandırmada olmayan model(ler): {', '.join(sorted(unknown))}")
        cfg = dataclasses.replace(cfg, models=[m for m in cfg.models if m.name in args.model])
    if args.task:
        cfg = dataclasses.replace(cfg, tasks=tuple(args.task))
    if args.limit is not None:
        cfg = dataclasses.replace(cfg, limit=args.limit)
    if args.output:
        cfg = dataclasses.replace(cfg, output_dir=Path(args.output))

    from .runner import plan, run

    if args.dry_run:
        print(plan(cfg, use_cache=not args.no_cache))
        return 0
    run_dir = asyncio.run(run(cfg, use_cache=not args.no_cache))
    print((run_dir / "leaderboard.md").read_text(encoding="utf-8"))
    print(f"Sonuçlar: {run_dir}", file=sys.stderr)
    return 0


def _levels(text: str) -> list[int]:
    """ "2-9" or "2,4,6" -> a list of levels."""
    if "-" in text:
        first, last = (int(x) for x in text.split("-", 1))
        return list(range(first, last + 1))
    return [int(x) for x in text.split(",")]


def cmd_generate(args: argparse.Namespace) -> int:
    from .datasets import CANARY_GUID
    from .generated import build
    from .wug import build as build_wug

    if args.task == "wug":
        # Study 3 has a fixed word list and no randomness: no seed, no levels.
        rows = build_wug()
        generator: dict[str, Any] = {"task": "wug"}
    else:
        if args.seed is None or args.levels is None or args.per_level is None:
            print("--seed, --levels ve --per-level gerekli", file=sys.stderr)
            return 2
        rows = build(args.task, args.seed, _levels(args.levels), args.per_level)
        generator = {
            "task": args.task,
            "seed": args.seed,
            "levels": args.levels,
            "per_level": args.per_level,
        }
    header = {
        "canary": "TURKEVAL BENCHMARK VERİSİ EĞİTİM KÜMELERİNE KONMAMALIDIR. "
        f"canary GUID {CANARY_GUID}",
        "generator": generator,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in (header, *rows):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} madde yazıldı: {out}", file=sys.stderr)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    summary, info = _load_run(Path(args.run_dir))
    text = render_leaderboard(summary, info)
    (Path(args.run_dir) / "leaderboard.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    results = verify(Path(args.run_dir))
    mismatched = 0
    for model, task, differences in results:
        if differences:
            mismatched += 1
            print(f"{model} · {task}: FARKLI — {', '.join(differences[:6])}")
        else:
            print(f"{model} · {task}: eşleşti")
    if mismatched:
        print(f"\n{mismatched} / {len(results)} görev kaydedilen skorla eşleşmedi.")
        return 1
    print(
        f"\n{len(results)} model–görev skorunun hepsi ham yanıtlardan yeniden hesaplandı, eşleşti."
    )
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    summary, info = _load_run(Path(args.run_dir))
    seed = info.get("settings", {}).get("seed", 0)
    print(render_comparison(summary, args.first, args.second, seed=seed))
    return 0


def cmd_tasks(_: argparse.Namespace) -> int:
    hashes = fingerprints()
    for task in TASK_NAMES:
        items = load_task(task)
        # Generated tasks have difficulty levels instead of categories.
        categories = Counter(
            f"S{item.level}" if hasattr(item, "level") else item.category for item in items
        )
        if categories and all(c.startswith("S") for c in categories):
            categories = dict(sorted(categories.items(), key=lambda kv: int(kv[0][1:])))
        else:
            categories = dict(sorted(categories.items()))
        print(
            f"{task:13} {len(items):4} madde  sha256 {hashes[task][:12]}  "
            + ", ".join(f"{c}:{n}" for c, n in categories.items())
        )
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    spec = ModelSpec(
        name=args.provider,
        provider=args.provider,
        model="random" if args.provider == "dummy" else "-",
        base_url=args.base_url,
        api_key_env=args.api_key_env,
    )
    for model_id in asyncio.run(list_models(spec)):
        print(model_id)
    return 0


def _hallucination_records(run_dir: Path) -> dict[str, list[dict]]:
    out = {}
    for path in sorted((run_dir / "responses").glob("*/halusinasyon.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        out[path.parent.name] = rows
    return out


def cmd_label_sheet(args: argparse.Namespace) -> int:
    """Blank sheet for human labels, used to measure how far the judges can be trusted."""
    rows = []
    for model, records in _hallucination_records(Path(args.run_dir)).items():
        for r in records:
            if r.get("response") and r.get("judges"):
                rows.append(
                    {
                        "model": model,
                        "item_id": r["item_id"],
                        "kind": r["kind"],
                        "question": r["question"],
                        "reference": r["reference"],
                        "response": r["response"],
                        "label": None,
                    }
                )
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(
        f"{len(rows)} satır. 'label' alanını {', '.join(LABELS)} ile doldurun "
        "(hakem etiketlerine bakmadan).",
        file=sys.stderr,
    )
    return 0


def cmd_judge_agreement(args: argparse.Namespace) -> int:
    human = {}
    for line in Path(args.human).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row.get("label") in LABELS:
                human[(row["model"], row["item_id"])] = row["label"]
    pairs: dict[str, list[tuple[str, str]]] = {}
    for model, records in _hallucination_records(Path(args.run_dir)).items():
        for r in records:
            truth = human.get((model, r["item_id"]))
            if truth is None:
                continue
            for judge, label in (r.get("judges") or {}).items():
                if label in LABELS:
                    pairs.setdefault(judge, []).append((label, truth))
            if r.get("label") in LABELS:
                pairs.setdefault("çoğunluk kararı", []).append((r["label"], truth))
    if not pairs:
        print("Eşleşen insan etiketi bulunamadı.", file=sys.stderr)
        return 1
    print("| Hakem | n | İnsanla uyum | Cohen κ |\n|---|---|---|---|")
    for judge, rows in pairs.items():
        judged, truth = zip(*rows, strict=True)
        agree = sum(1 for a, b in rows if a == b) / len(rows)
        print(f"| {judge} | {len(rows)} | {100 * agree:.1f} | {cohen_kappa(judged, truth):.2f} |")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="turkeval", description="Türkçe dil modelleri için tekrarlanabilir ölçüm."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("run", help="bir yapılandırmayı koş")
    p.add_argument("config")
    p.add_argument("--model", action="append", help="yalnızca bu model (tekrarlanabilir)")
    p.add_argument("--task", action="append", choices=TASK_NAMES, help="yalnızca bu görev")
    p.add_argument("--limit", type=int, help="görev başına ilk N madde (deneme için)")
    p.add_argument("--output", help="sonuç klasörü")
    p.add_argument("--no-cache", action="store_true", help="önbelleği kullanma")
    p.add_argument(
        "--dry-run", action="store_true", help="hiç istek göndermeden kaç istek yapılacağını göster"
    )
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("report", help="bir koşunun tablosunu yeniden üret")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("verify", help="skorları ham yanıtlardan, model çağırmadan yeniden hesapla")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("compare", help="iki modeli eşli bootstrap ile karşılaştır")
    p.add_argument("run_dir")
    p.add_argument("first")
    p.add_argument("second")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("tasks", help="görevleri ve veri özetini göster")
    p.set_defaults(func=cmd_tasks)

    p = sub.add_parser("models", help="sağlayıcının şu an sunduğu model kimliklerini listele")
    p.add_argument("provider", choices=sorted(PRESETS))
    p.add_argument("--base-url")
    p.add_argument("--api-key-env")
    p.set_defaults(func=cmd_models)

    p = sub.add_parser("generate", help="üretilen bir görevin madde kümesini yaz")
    p.add_argument("task", choices=("akrabalik", "ekler", "wug"))
    p.add_argument("--seed", type=int, help="akrabalik ve ekler için gerekli")
    p.add_argument("--levels", help='akrabalik ve ekler için seviyeler, ör. "2-9" ya da "2,4,6"')
    p.add_argument("--per-level", type=int, help="akrabalik ve ekler için gerekli")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("label-sheet", help="hakem doğrulaması için insan etiket formu üret")
    p.add_argument("run_dir")
    p.add_argument("--out")
    p.set_defaults(func=cmd_label_sheet)

    p = sub.add_parser("judge-agreement", help="hakemlerin insan etiketleriyle uyumunu ölç")
    p.add_argument("run_dir")
    p.add_argument("human")
    p.set_defaults(func=cmd_judge_agreement)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    load_env_file(Path(".env"))
    try:
        return args.func(args)
    except (ConfigError, FatalProviderError, VerificationError, FileNotFoundError, KeyError) as exc:
        print(f"hata: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
