"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_reasoning_filter_does_not_delete_a_different_tag_name() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = "<think-output>payload</think>tail"
    assert strip_think_blocks(text) == text
