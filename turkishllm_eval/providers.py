"""Model providers behind one small async interface.

Two wire formats cover every supported backend:

* the native Anthropic Messages API (``anthropic``), and
* the OpenAI Chat Completions format, which OpenAI, Gemini (OpenAI-compatible endpoint),
  OpenRouter, vLLM, Ollama and most self-hosted servers speak.

Nothing here retries on its own: both SDKs already retry connection errors, 429 and 5xx
responses with exponential backoff (``max_retries``). Errors that a retry cannot fix
(bad key, unknown model, no permission) are raised as :class:`FatalProviderError` so a run
stops instead of quietly scoring hundreds of failed requests.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import random
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from .config import ModelSpec


@dataclass(frozen=True)
class Request:
    prompt: str
    system: str | None = None
    schema: dict[str, Any] | None = None  # JSON schema -> structured output


@dataclass(frozen=True)
class Completion:
    text: str
    finish: str  # "stop" | "length" | "refusal"
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "finish": self.finish,
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Completion:
        return cls(**data)


class Client(Protocol):
    spec: ModelSpec

    async def complete(self, request: Request) -> Completion: ...


class FatalProviderError(RuntimeError):
    """An error that will not go away by retrying (auth, unknown model, permissions)."""


@dataclass(frozen=True)
class Preset:
    base_url: str | None
    key_env: str | None
    family: str | None
    token_param: str = "max_tokens"


PRESETS: dict[str, Preset] = {
    # No key variable: the SDK itself reads ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an
    # `ant auth login` profile.
    "anthropic": Preset(None, None, "anthropic"),
    "openai": Preset(None, "OPENAI_API_KEY", "openai", "max_completion_tokens"),
    "gemini": Preset(
        "https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "google"
    ),
    "openrouter": Preset("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", None),
    "vllm": Preset("http://localhost:8000/v1", None, None),
    "ollama": Preset("http://localhost:11434/v1", None, None),
    "openai_compat": Preset(None, None, None),
    "dummy": Preset(None, None, "dummy"),
}

_ROUTED_FAMILIES = {
    "anthropic": "anthropic",
    "claude": "anthropic",
    "openai": "openai",
    "gpt": "openai",
    "google": "google",
    "gemini": "google",
    "gemma": "google",
    "meta-llama": "meta",
    "llama": "meta",
    "mistralai": "mistral",
    "mistral": "mistral",
    "qwen": "qwen",
    "deepseek": "deepseek",
}


def model_family(spec: ModelSpec) -> str:
    """Vendor family, used to keep a model from judging its own answers."""
    if spec.family:
        return spec.family
    preset_family = PRESETS[spec.provider].family
    if preset_family:
        return preset_family
    model_id = spec.model.lower()
    vendor = model_id.split("/", 1)[0] if "/" in model_id else model_id.split("-", 1)[0]
    vendor = vendor.split(":", 1)[0]
    return _ROUTED_FAMILIES.get(vendor, vendor)


def _api_key(spec: ModelSpec, preset: Preset) -> str | None:
    env = spec.api_key_env or preset.key_env
    if env is None:
        return None
    key = os.environ.get(env)
    if not key:
        raise FatalProviderError(f"{spec.name}: {env} ortam değişkeni tanımlı değil.")
    return key


class AnthropicClient:
    def __init__(self, spec: ModelSpec) -> None:
        from anthropic import AsyncAnthropic

        self.spec = spec
        options: dict[str, Any] = {}
        if spec.api_key_env:  # an explicit variable must exist
            options["api_key"] = _api_key(spec, PRESETS["anthropic"])
        self._client = AsyncAnthropic(
            base_url=spec.base_url,
            max_retries=spec.max_retries,
            timeout=spec.timeout,
            **options,
        )

    def _params(self, request: Request) -> dict[str, Any]:
        params = dict(self.spec.params)
        output_config: dict[str, Any] = {}
        if "effort" in params:
            output_config["effort"] = params.pop("effort")
        if request.schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": request.schema}
        kwargs: dict[str, Any] = {
            "model": self.spec.model,
            "max_tokens": self.spec.max_tokens,
            "messages": [{"role": "user", "content": request.prompt}],
            **params,
        }
        if request.system:
            kwargs["system"] = request.system
        if output_config:
            kwargs["output_config"] = output_config
        return kwargs

    @staticmethod
    def _completion(message: Any) -> Completion:
        text = "".join(block.text for block in message.content if block.type == "text")
        finish = {"refusal": "refusal", "max_tokens": "length"}.get(
            message.stop_reason or "", "stop"
        )
        return Completion(
            text=text,
            finish=finish,
            model=message.model,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
        )

    def _fatal(self, exc: Exception) -> FatalProviderError:
        import anthropic

        if isinstance(exc, TypeError) and "authentication" in str(exc):
            return FatalProviderError(
                f"{self.spec.name}: Anthropic kimlik bilgisi bulunamadı. `ant auth login` ile "
                "oturum açın ya da ANTHROPIC_API_KEY tanımlayın."
            )
        if isinstance(
            exc,
            anthropic.AuthenticationError
            | anthropic.PermissionDeniedError
            | anthropic.NotFoundError,
        ):
            return FatalProviderError(f"{self.spec.name}: {exc}")
        raise exc

    async def complete(self, request: Request) -> Completion:
        try:
            # Streaming keeps long thinking + answer generations clear of HTTP timeouts.
            async with self._client.messages.stream(**self._params(request)) as stream:
                message = await stream.get_final_message()
        except Exception as exc:
            fatal = self._fatal(exc)
            if fatal is None:
                raise
            raise fatal from exc
        return self._completion(message)

    async def complete_batch(
        self, requests: list[Request], poll_seconds: float = 20.0
    ) -> list[Completion | None]:
        """Send ``requests`` through the Message Batches API (half the token price) and wait
        for the results; ``None`` marks a request that errored or expired in the batch."""
        try:
            batch = await self._client.messages.batches.create(
                requests=[
                    {"custom_id": str(i), "params": self._params(r)} for i, r in enumerate(requests)
                ]
            )
            while batch.processing_status != "ended":
                await asyncio.sleep(poll_seconds)
                batch = await self._client.messages.batches.retrieve(batch.id)
            out: list[Completion | None] = [None] * len(requests)
            async for item in await self._client.messages.batches.results(batch.id):
                if item.result.type == "succeeded":
                    out[int(item.custom_id)] = self._completion(item.result.message)
        except Exception as exc:
            fatal = self._fatal(exc)
            if fatal is None:
                raise
            raise fatal from exc
        return out


_THINK = re.compile(r"<think>.*?(?:</think>|$)", re.DOTALL | re.IGNORECASE)


def strip_reasoning(text: str) -> str:
    """Drop inline ``<think>…</think>`` blocks that some open reasoning models return in the
    answer itself; an unterminated block (cut off by the token limit) leaves no answer."""
    return _THINK.sub("", text).strip()


class OpenAICompatClient:
    def __init__(self, spec: ModelSpec) -> None:
        from openai import AsyncOpenAI

        self.spec = spec
        self._preset = PRESETS[spec.provider]
        base_url = spec.base_url or self._preset.base_url
        if spec.provider == "openai_compat" and not base_url:
            raise FatalProviderError(f"{spec.name}: openai_compat sağlayıcısı base_url ister.")
        self._client = AsyncOpenAI(
            api_key=_api_key(spec, self._preset) or "yerel",
            base_url=base_url,
            max_retries=spec.max_retries,
            timeout=spec.timeout,
        )

    async def complete(self, request: Request) -> Completion:
        import openai

        messages = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})
        kwargs: dict[str, Any] = {
            "model": self.spec.model,
            "messages": messages,
            self._preset.token_param: self.spec.max_tokens,
            **self.spec.params,
        }
        if request.schema is not None:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "sonuc", "strict": True, "schema": request.schema},
            }
        try:
            response = await self._client.chat.completions.create(**kwargs)
        except (
            openai.AuthenticationError,
            openai.PermissionDeniedError,
            openai.NotFoundError,
        ) as exc:
            raise FatalProviderError(f"{self.spec.name}: {exc}") from exc
        if not response.choices:
            return Completion(text="", finish="refusal", model=response.model)
        choice = response.choices[0]
        message = choice.message
        if getattr(message, "refusal", None) or choice.finish_reason == "content_filter":
            finish = "refusal"
        elif choice.finish_reason == "length":
            finish = "length"
        else:
            finish = "stop"
        usage = response.usage
        return Completion(
            text=strip_reasoning(message.content or ""),
            finish=finish,
            model=response.model,
            input_tokens=usage.prompt_tokens if usage else None,
            output_tokens=usage.completion_tokens if usage else None,
        )


_OPTION_LINE = re.compile(r"^([A-E])\) ", re.MULTILINE)


class DummyClient:
    """Offline baseline. ``model: random`` picks a seeded random option, ``model: first``
    always answers ``A``. Open-ended questions get an abstention."""

    def __init__(self, spec: ModelSpec) -> None:
        if spec.model not in {"random", "first"}:
            raise FatalProviderError(f"{spec.name}: dummy model 'random' ya da 'first' olmalı.")
        self.spec = spec

    async def complete(self, request: Request) -> Completion:
        await asyncio.sleep(0)
        letters = _OPTION_LINE.findall(request.prompt)
        if not letters:
            return Completion(text="Bunu bilmiyorum.", finish="stop", model=self.spec.model)
        if self.spec.model == "first":
            return Completion(text=letters[0], finish="stop", model=self.spec.model)
        salt = self.spec.params.get("seed", 0)
        digest = hashlib.sha256(f"{salt}:{request.prompt}".encode()).digest()
        rng = random.Random(digest)
        return Completion(text=rng.choice(letters), finish="stop", model=self.spec.model)


def make_client(spec: ModelSpec) -> Client:
    if spec.provider == "anthropic":
        return AnthropicClient(spec)
    if spec.provider == "dummy":
        return DummyClient(spec)
    return OpenAICompatClient(spec)


async def list_models(spec: ModelSpec) -> list[str]:
    """Model ids the provider currently serves (``turkeval models``)."""
    client = make_client(spec)
    if isinstance(client, DummyClient):
        return ["random", "first"]
    inner = client._client
    return sorted([model.id async for model in inner.models.list()])
