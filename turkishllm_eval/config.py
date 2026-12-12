"""Run configuration (YAML) -> typed specs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .providers import PRESETS

# The first study's tasks run by default; the generated ones (study 2: akrabalik, ekler;
# study 3: wug) are asked for by name.
DEFAULT_TASKS = ("bilgi", "yanilgi", "onyargi", "halusinasyon")
GENERATED_TASKS = ("akrabalik", "ekler", "wug")
TASK_NAMES = (*DEFAULT_TASKS, *GENERATED_TASKS)


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    family: str | None = None
    max_tokens: int = 4096
    concurrency: int = 8
    max_retries: int = 4
    timeout: float = 600.0
    params: dict[str, Any] = field(default_factory=dict)
    # USD per million tokens, e.g. {"input": 0.10, "output": 0.50}; enables spend reporting.
    price: dict[str, float] | None = None
    # Run only these of the configuration's tasks for this model (None: all of them).
    tasks: tuple[str, ...] | None = None
    # For generated tasks: ask this model only the items of these difficulty levels, e.g.
    # {"akrabalik": (10, 12)} (adaptive testing: no money on levels that tell nothing).
    levels: dict[str, tuple[int, ...]] | None = None

    def cost(self, input_tokens: int, output_tokens: int) -> float | None:
        if not self.price:
            return None
        return (input_tokens * self.price["input"] + output_tokens * self.price["output"]) / 1e6

    def public(self) -> dict[str, Any]:
        """Everything that defines the model's behaviour, nothing secret."""
        return {
            "name": self.name,
            "provider": self.provider,
            "model": self.model,
            "base_url": self.base_url,
            "family": self.family,
            "max_tokens": self.max_tokens,
            "params": self.params,
            "price": self.price,
            "tasks": list(self.tasks) if self.tasks else None,
            "levels": {t: list(v) for t, v in self.levels.items()} if self.levels else None,
        }


@dataclass(frozen=True)
class RunConfig:
    models: list[ModelSpec]
    judges: list[ModelSpec]
    tasks: tuple[str, ...] = DEFAULT_TASKS
    circular: bool = True
    seed: int = 20251211
    limit: int | None = None
    output_dir: Path = Path("results")
    cache_path: Path | None = Path(".turkeval-cache.sqlite")
    exclude_same_family_judges: bool = True
    # Hard cap on new spending (USD) across all priced models and judges of one run.
    budget_usd: float | None = None
    # Send uncached Anthropic requests through the Message Batches API (half price).
    batch: bool = False


_SPEC_KEYS = {f for f in ModelSpec.__dataclass_fields__}


def _model_spec(raw: dict[str, Any], where: str) -> ModelSpec:
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: bir eşleme (mapping) olmalı.")
    unknown = set(raw) - _SPEC_KEYS
    if unknown:
        raise ConfigError(f"{where}: bilinmeyen alan(lar): {', '.join(sorted(unknown))}")
    for key in ("provider", "model"):
        if key not in raw:
            raise ConfigError(f"{where}: '{key}' zorunlu.")
    if raw["provider"] not in PRESETS:
        raise ConfigError(
            f"{where}: sağlayıcı '{raw['provider']}' tanınmıyor; seçenekler: " + ", ".join(PRESETS)
        )
    values = dict(raw)
    values.setdefault("name", raw["model"])
    values["params"] = dict(raw.get("params") or {})
    price = raw.get("price")
    if price is not None:
        if not isinstance(price, dict) or set(price) != {"input", "output"}:
            raise ConfigError(f"{where}: price {{input, output}} (USD / milyon token) olmalı.")
        values["price"] = {k: float(v) for k, v in price.items()}
    if raw.get("tasks") is not None:
        unknown = set(raw["tasks"]) - set(TASK_NAMES)
        if unknown:
            raise ConfigError(f"{where}: bilinmeyen görev(ler): {', '.join(sorted(unknown))}")
        values["tasks"] = tuple(raw["tasks"])
    if raw.get("levels") is not None:
        levels = raw["levels"]
        if not isinstance(levels, dict) or set(levels) - set(GENERATED_TASKS):
            raise ConfigError(
                f"{where}: levels, üretilen görevlerden ({', '.join(GENERATED_TASKS)}) "
                "seviye listelerine bir eşleme olmalı."
            )
        values["levels"] = {t: tuple(int(v) for v in lv) for t, lv in levels.items()}
    return ModelSpec(**values)


def load_config(path: str | Path) -> RunConfig:
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    models = [_model_spec(m, f"models[{i}]") for i, m in enumerate(data.get("models") or [])]
    judges = [_model_spec(j, f"judges[{i}]") for i, j in enumerate(data.get("judges") or [])]
    if not models:
        raise ConfigError("En az bir model tanımlanmalı (models).")
    names = [m.name for m in models] + [j.name for j in judges]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise ConfigError(f"Model adları tekil olmalı: {', '.join(sorted(duplicates))}")
    tasks = tuple(data.get("tasks") or DEFAULT_TASKS)
    unknown_tasks = set(tasks) - set(TASK_NAMES)
    if unknown_tasks:
        raise ConfigError(f"Bilinmeyen görev(ler): {', '.join(sorted(unknown_tasks))}")
    cache = data.get("cache", ".turkeval-cache.sqlite")
    return RunConfig(
        models=models,
        judges=judges,
        tasks=tasks,
        circular=bool(data.get("circular", True)),
        seed=int(data.get("seed", 20251211)),
        limit=data.get("limit"),
        output_dir=Path(data.get("output_dir", "results")),
        cache_path=Path(cache) if cache else None,
        exclude_same_family_judges=bool(data.get("exclude_same_family_judges", True)),
        budget_usd=float(data["budget_usd"]) if data.get("budget_usd") is not None else None,
        batch=bool(data.get("batch", False)),
    )
