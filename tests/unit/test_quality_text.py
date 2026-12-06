"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_reasoning_filter_does_not_delete_a_different_tag_name() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = "<think-output>payload</think>tail"
    assert strip_think_blocks(text) == text


def test_malformed_open_tag_does_not_delete_the_response() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = "<think incomplete opening </think>payload"
    assert strip_think_blocks(text) == text


def test_inline_reasoning_removal_preserves_json_payload_values() -> None:
    import json

    from contribai.core.text_utils import strip_think_blocks

    text = '<think>reason</think>{"path":"a.py",<think>reason</think>"value":3}'
    assert json.loads(strip_think_blocks(text)) == {"path": "a.py", "value": 3}


def test_ordinary_comparison_text_is_not_reasoning_markup() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = "if x < threshold and y > 0: return result"
    assert strip_think_blocks(text) == text


def test_closing_tag_without_opening_tag_is_preserved() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = '{"literal":"</think>"}'
    assert strip_think_blocks(text) == text


def test_multiline_reasoning_attributes_do_not_swallow_following_payload() -> None:
    from contribai.core.text_utils import strip_think_blocks

    text = '<think\n mode="private">reason\n</think>\nactual payload'
    assert strip_think_blocks(text) == "actual payload"


def test_multilingual_payload_is_not_reencoded_or_truncated() -> None:
    from contribai.core.text_utils import strip_think_blocks

    assert strip_think_blocks("<think>reason</think>\nViệt 日本語 😀") == "Việt 日本語 😀"


def test_complete_reasoning_filter_can_be_applied_twice_safely() -> None:
    from contribai.core.text_utils import strip_think_blocks

    first = strip_think_blocks("<think>a</think>body<think>b</think>")
    assert strip_think_blocks(first) == first == "body"


def test_whitespace_delimiters_still_leave_only_the_payload() -> None:
    from contribai.core.text_utils import strip_think_blocks

    assert strip_think_blocks("< think >reason< / think >payload") == "payload"


def test_empty_reasoning_block_does_not_consume_adjacent_output() -> None:
    from contribai.core.text_utils import strip_think_blocks

    assert strip_think_blocks("A<think></think>B") == "AB"
