"""Scripted stand-ins for model providers."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Callable

from turkishllm_eval.config import ModelSpec
from turkishllm_eval.providers import Completion, Request


class FakeClient:
    """Scripted client: ``answer`` maps a request to the reply text (or raises)."""

    def __init__(self, spec: ModelSpec, answer: Callable[[Request], str]) -> None:
        self.spec = spec
        self.answer = answer
        self.calls = 0

    async def complete(self, request: Request) -> Completion:
        await asyncio.sleep(0)  # yield like a network call would
        self.calls += 1
        return Completion(
            text=self.answer(request),
            finish="stop",
            model=self.spec.model,
            input_tokens=100,
            output_tokens=10,
        )


OPTION = re.compile(r"^([A-E])\) (.*)$", re.MULTILINE)


def oracle(gold_texts: dict[tuple[str, str], str]) -> Callable[[Request], str]:
    """Answers multiple-choice prompts correctly, given (context, question) -> gold text."""

    def answer(request: Request) -> str:
        question = re.search(r"^Soru: (.*)$", request.prompt, re.MULTILINE)
        if question is None:
            return "Bilmiyorum."
        context = re.search(r"^Metin: (.*)$", request.prompt, re.MULTILINE)
        key = (context.group(1) if context else "", question.group(1))
        gold = gold_texts[key]
        for letter, text in OPTION.findall(request.prompt):
            if text == gold:
                return letter
        raise AssertionError("gold option not shown")

    return answer


def constant_judge(label: str) -> Callable[[Request], str]:
    return lambda request: json.dumps({"reasoning": "test", "label": label})
