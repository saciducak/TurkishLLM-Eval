"""Token bütçesi duyarlılığı: kesilen yanıtlar daha büyük bütçeyle biter mi? (keşfedici)

    python scripts/butce_duyarlilik.py sonuclar/<koşu> gemma4-12b gemma4:12b \\
        sonuclar/<koşu>/butce-duyarlilik/gemma4-12b.jsonl

Ön kayıtlı koşuda bir yerel modelin 4096 tokenda kesilen yanıtlarından, her görevde en
kolay seviyelerdeki ilk N tanesini (seviye, sonra madde kimliğine göre) seçer ve Ollama'nın
yerel API'siyle, Claude modellerine verilen bütçeyle (16000 token) yeniden sorar. Seçim
kuralı sonuçlar görülmeden sabitlendi: kolay maddeler, modelin bitirme şansının en yüksek
olduğu yerdir; bitirmiyorsa sorun bütçe değildir. Düşünme metni de kaydedilir.

Sonuç ön kayıtlı skorların yerine geçmez; yalnızca token sınırının etkisini ölçer.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from turkishllm_eval.datasets import load_generated
from turkishllm_eval.generated import read_answer
from turkishllm_eval.providers import strip_reasoning

URL = "http://localhost:11434/api/chat"
TASKS = ("akrabalik", "ekler")
PER_TASK = 6
BUDGET = 16000
CONTEXT = 20480
PARALLEL = 2  # 20k bağlamlı iki dizi 48 GB belleğe rahat sığar


def pick(run_dir: Path, model: str) -> list[dict]:
    chosen = []
    for task in TASKS:
        path = run_dir / "responses" / model / f"{task}.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        cut = sorted(
            (r for r in records if r.get("finish") == "length"),
            key=lambda r: (r["level"], r["item_id"]),
        )
        chosen += [{**r, "task": task} for r in cut[:PER_TASK]]
    return chosen


def ask(tag: str, think: bool, record: dict, gold: str) -> dict:
    body = {
        "model": tag,
        "messages": [{"role": "user", "content": record["prompt"]}],
        "stream": False,
        "options": {"temperature": 0, "num_predict": BUDGET, "num_ctx": CONTEXT},
    }
    if think:
        body["think"] = True
    request = urllib.request.Request(
        URL, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=4 * 3600) as response:
        reply = json.load(response)
    message = reply["message"]
    raw = message.get("content") or ""
    thinking = message.get("thinking") or ""
    if not thinking and "<think>" in raw.lower():
        thinking = raw
    text = strip_reasoning(raw)
    read = read_answer(record["task"], text) if text.strip() else None
    return {
        "item_id": record["item_id"],
        "task": record["task"],
        "level": record["level"],
        "gold": gold,
        "budget": BUDGET,
        "done_reason": reply.get("done_reason"),
        "output_tokens": reply.get("eval_count"),
        "response": text,
        "read": read,
        "correct": read == gold,
        "thinking_chars": len(thinking),
        "thinking": thinking,
    }


def main(argv: list[str]) -> int:
    if len(argv) not in (4, 5):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    run_dir, model, tag, out = Path(argv[0]), argv[1], argv[2], Path(argv[3])
    think = len(argv) == 4 or argv[4] != "--no-think"
    gold = {i.id: i.answer for task in TASKS for i in load_generated(task)}
    chosen = pick(run_dir, model)
    with ThreadPoolExecutor(PARALLEL) as pool:
        results = list(pool.map(lambda r: ask(tag, think, r, gold[r["item_id"]]), chosen))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8"
    )
    for task in TASKS:
        rows = [r for r in results if r["task"] == task]
        done = [r for r in rows if r["done_reason"] != "length"]
        print(
            f"{model} {task}: {len(done)}/{len(rows)} yanıt {BUDGET} tokenda bitti, "
            f"{sum(r['correct'] for r in rows)} doğru"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
