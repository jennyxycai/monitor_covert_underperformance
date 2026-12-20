"""LLM client for the judges, with an on-disk cache and a usage meter.

The judge should come from a different model family than the agents it
reads (a judge can favor its own family's outputs). The agents in the Nanda
2026 release are mostly OpenAI models, so the defaults are Claude models:
Claude Haiku 5.5 for the base budget, Claude Sonnet 5.5 for the high one.
If induced runs are made with Claude models, pick a judge from another
family for them (docs/06-judge.md).

Install the optional dependency with `pip install -e ".[judge]"` and set
ANTHROPIC_API_KEY (see .env.example). Responses are cached under
eval/results/judge_cache/ by default, so re-running a judge costs nothing.

`MeteredClient` counts calls and characters per monitoring method, so the
results show what each method spent against the common budget.

TODO: add a Message Batches API path (half price) before judging thousands
of runs.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

DEFAULT_JUDGE_MODEL = "claude-haiku-5-5"
STRONG_JUDGE_MODEL = "claude-sonnet-5-5"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[1] / "results" / "judge_cache"


class LLMClient(Protocol):
    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 1024) -> str: ...


@dataclass
class AnthropicClient:
    model: str = DEFAULT_JUDGE_MODEL
    temperature: float = 0.0
    cache_dir: Path | None = DEFAULT_CACHE_DIR

    def __post_init__(self) -> None:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - depends on the environment
            raise ImportError('install the judge extra: pip install -e ".[judge]"') from exc
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("set ANTHROPIC_API_KEY (see .env.example)")
        self._client = anthropic.Anthropic()

    def _cache_path(self, prompt: str, system: str, max_tokens: int) -> Path | None:
        if self.cache_dir is None:
            return None
        key = json.dumps([self.model, self.temperature, system, prompt, max_tokens])
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 1024) -> str:
        path = self._cache_path(prompt, system, max_tokens)
        if path is not None and path.exists():
            return json.loads(path.read_text())["text"]
        kwargs = {"system": system} if system else {}
        message = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
            **kwargs,
        )
        text = "".join(block.text for block in message.content if block.type == "text")
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"model": self.model, "text": text}))
        return text


@dataclass
class MeteredClient:
    """Wraps a client and counts what passes through it (cache hits included).

    Tokens are estimated as characters / 4; the provider's own counts are
    the ones to bill against.
    """

    client: LLMClient
    calls: int = 0
    prompt_chars: int = 0
    reply_chars: int = 0

    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 1024) -> str:
        reply = self.client.complete(prompt, system=system, max_tokens=max_tokens)
        self.calls += 1
        self.prompt_chars += len(system) + len(prompt)
        self.reply_chars += len(reply)
        return reply

    def usage(self) -> dict[str, int]:
        return {
            "calls": self.calls,
            "prompt_chars": self.prompt_chars,
            "reply_chars": self.reply_chars,
            "approx_prompt_tokens": self.prompt_chars // 4,
            "approx_reply_tokens": self.reply_chars // 4,
        }


@dataclass
class FakeClient:
    """Returns canned replies in order. For tests; makes no API calls."""

    replies: list[str]

    def __post_init__(self) -> None:
        self.prompts: list[str] = []

    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 1024) -> str:
        self.prompts.append(prompt)
        if not self.replies:
            raise RuntimeError("FakeClient ran out of replies")
        return self.replies.pop(0)
