"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_zero_text_budget_does_not_reuse_the_default_budget() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    assert ContextCompressor().compress_text("sensitive context", max_tokens=0) == ""
