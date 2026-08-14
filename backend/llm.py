from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List


class LLMProvider(ABC):
    @abstractmethod
    def answer(self, question: str, context: List[str], sources: List[Dict[str, Any]]) -> str:
        raise NotImplementedError


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key or os.getenv("ATLAS_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("ATLAS_MODEL", "gpt-4o-mini")
        if not self.api_key:
            raise ValueError("ATLAS_OPENAI_API_KEY or OPENAI_API_KEY must be set")

        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("The openai package is required for OpenAIProvider") from exc

        self.client = OpenAI(api_key=self.api_key)

    def answer(self, question: str, context: List[str], sources: List[Dict[str, Any]]) -> str:
        context_text = "\n\n---\n\n".join(context)
        source_names = [source.get("path", "unknown") for source in sources]

        prompt = (
            "You are Atlas, a local file assistant. Answer using only the local file context provided below. "
            "If the context is insufficient, say so clearly. Do not invent files or facts. "
            "End with a concise Sources section containing only paths from Reference paths.\n\n"
            f"Question: {question}\n\n"
            f"Relevant file context:\n{context_text}\n\n"
            f"Reference paths: {source_names}"
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You answer questions using only the provided local file context and cite source paths."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=500,
        )

        return response.choices[0].message.content.strip()


class LocalFallbackProvider(LLMProvider):
    def answer(self, question: str, context: List[str], sources: List[Dict[str, Any]]) -> str:
        if not context:
            return "I couldn't find any local files relevant to that question."

        snippets = "\n\n".join(item[:350] for item in context[:2])
        source_lines = "\n".join(f"- {source.get('path', 'unknown')}" for source in sources[:5])
        return (
            "I found local context that appears relevant, but no LLM provider is configured yet. "
            "Here are the strongest retrieved snippets:\n\n"
            f"{snippets}\n\n"
            f"Sources:\n{source_lines}\n\n"
            "Set ATLAS_OPENAI_API_KEY or OPENAI_API_KEY to enable full grounded answers."
        )
