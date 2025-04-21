"""
AI Utilities
============

Thin wrappers around :mod:`gpt_utils` that expose a stable surface for tests and
other modules.  The goal is to decouple callers from the large gpt_utils module
while still reusing its caching / fallback logic.
"""

from typing import Optional, Tuple

import gpt_utils


def preprocess_text(text: Optional[str]) -> str:
    """Normalize user-provided text before送往 LLM."""
    return gpt_utils.clean_text((text or "").strip())


def semantic_cache_lookup(
    text: str,
    *,
    kind: str = "resolution",
    threshold: Optional[float] = None,
    source_id: str = ""
) -> Optional[str]:
    """Return cached response if available."""
    normalized = preprocess_text(text)
    return gpt_utils.find_semantic_cache(
        normalized,
        kind=kind,
        threshold=threshold,
        source_id=source_id,
    )


def semantic_cache_store(text: str, response: str, *, kind: str = "resolution") -> None:
    """Persist新的快取內容。"""
    normalized = preprocess_text(text)
    gpt_utils.add_to_semantic_cache(normalized, response, kind=kind)


async def summarize_with_fallback(
    resolution_text: str,
    summary_input: str,
    *,
    source_id: str = ""
) -> Tuple[str, str]:
    """
    Run「Power Automate → 本地模型」三層 fallback，並回傳 (solution, summary)。
    """
    return await gpt_utils.analyze_with_ai_builder_then_fallback(
        preprocess_text(resolution_text),
        preprocess_text(summary_input),
        source_id=source_id,
    )


__all__ = [
    "preprocess_text",
    "semantic_cache_lookup",
    "semantic_cache_store",
    "summarize_with_fallback",
]
