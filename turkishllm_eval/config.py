"""Run configuration (YAML) -> typed specs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .providers import PRESETS

TASK_NAMES = ("bilgi", "yanilgi", "onyargi", "halusinasyon")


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
        }


@dataclass(frozen=True)
class RunConfig:
    models: list[ModelSpec]
    judges: list[ModelSpec]
    tasks: tuple[str, ...] = TASK_NAMES
    circular: bool = True
    seed: int = 20251211
    limit: int | None = None
    output_dir: Path = Path("results")
    cache_path: Path | None = Path(".turkeval-cache.sqlite")
    exclude_same_family_judges: bool = True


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
    tasks = tuple(data.get("tasks") or TASK_NAMES)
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
    )
