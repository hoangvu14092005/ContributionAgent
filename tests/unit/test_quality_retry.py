"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_retry_count_rejects_negative_boolean_and_fractional_values() -> None:
    import pytest

    from contribai.core.retry import async_retry

    for count in (-1, True, 0.5):
        with pytest.raises(ValueError):
            async_retry(max_retries=count)
