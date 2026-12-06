"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_retry_count_rejects_negative_boolean_and_fractional_values() -> None:
    import pytest

    from contribai.core.retry import async_retry

    for count in (-1, True, 0.5):
        with pytest.raises(ValueError):
            async_retry(max_retries=count)


def test_nonfinite_or_negative_retry_delays_are_rejected() -> None:
    import pytest

    from contribai.core.retry import async_retry

    for options in (
        {"base_delay": -1},
        {"max_delay": float("inf")},
        {"backoff_factor": float("nan")},
    ):
        with pytest.raises(ValueError):
            async_retry(**options)
