from __future__ import annotations

from collections.abc import Callable

import pytest

from turkishllm_eval.config import ModelSpec


@pytest.fixture
def spec() -> Callable[..., ModelSpec]:
    def make(name: str, provider: str = "openai_compat", **kwargs) -> ModelSpec:
        kwargs.setdefault("model", name)
        kwargs.setdefault("base_url", "http://localhost:1/v1")
        return ModelSpec(name=name, provider=provider, **kwargs)

    return make
