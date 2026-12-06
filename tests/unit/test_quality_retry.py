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


async def test_positive_jitter_never_exceeds_maximum_delay() -> None:
    from unittest.mock import AsyncMock, patch

    import pytest

    from contribai.core.retry import async_retry

    @async_retry(max_retries=1, base_delay=10, max_delay=10)
    async def fail() -> None:
        raise ValueError("temporary")

    with (
        patch("random.random", return_value=1),
        patch("contribai.core.retry.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(ValueError),
    ):
        await fail()
    assert sleep.await_args.args[0] <= 10


async def test_large_backoff_factor_keeps_the_original_failure() -> None:
    from unittest.mock import AsyncMock, patch

    import pytest

    from contribai.core.retry import async_retry

    @async_retry(max_retries=3, base_delay=100, max_delay=10, backoff_factor=0.5)
    async def decreasing() -> None:
        raise ValueError("original failure")

    with (
        patch("random.random", return_value=0.5),
        patch("contribai.core.retry.asyncio.sleep", new_callable=AsyncMock) as sleeps,
        pytest.raises(ValueError, match="original failure"),
    ):
        await decreasing()
    assert [call.args[0] for call in sleeps.await_args_list] == [10, 10, 10]

    @async_retry(max_retries=3, base_delay=1, max_delay=2, backoff_factor=1e308)
    async def fail() -> None:
        raise ValueError("original failure")

    with (
        patch("contribai.core.retry.asyncio.sleep", new_callable=AsyncMock),
        pytest.raises(ValueError, match="original failure"),
    ):
        await fail()


async def test_zero_retries_executes_once_without_sleeping() -> None:
    from unittest.mock import AsyncMock, patch

    import pytest

    from contribai.core.retry import async_retry

    calls = 0

    @async_retry(max_retries=0)
    async def fail() -> None:
        nonlocal calls
        calls += 1
        raise ValueError("terminal")

    with (
        patch("contribai.core.retry.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(ValueError),
    ):
        await fail()
    assert calls == 1
    sleep.assert_not_awaited()


async def test_nonretryable_exception_wins_when_both_rules_match() -> None:
    from unittest.mock import AsyncMock, patch

    import pytest

    from contribai.core.retry import async_retry

    @async_retry(retryable_exceptions=(Exception,), non_retryable_exceptions=(ValueError,))
    async def fail() -> None:
        raise ValueError("fatal")

    with (
        patch("contribai.core.retry.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(ValueError),
    ):
        await fail()
    sleep.assert_not_awaited()


def test_zero_capacity_cache_does_not_retain_or_evict_entries() -> None:
    from contribai.core.retry import LRUCache

    cache = LRUCache(max_size=0)
    cache.put("key", "value")
    assert cache.get("key") is None
    assert cache.stats["size"] == 0


def test_cache_capacity_is_a_nonnegative_integer() -> None:
    import pytest

    from contribai.core.retry import LRUCache

    for size in (-1, True, 1.5):
        with pytest.raises(ValueError):
            LRUCache(max_size=size)


def test_equivalent_keyword_order_has_one_cache_identity() -> None:
    from contribai.core.retry import LRUCache

    cache = LRUCache()
    assert cache._make_key(prompt="a", system="b") == cache._make_key(system="b", prompt="a")
    assert cache._make_key(value=1) != cache._make_key(value="1")


def test_update_at_capacity_retains_the_other_entry() -> None:
    from contribai.core.retry import LRUCache

    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 3)
    assert cache.get("a") == 3
    assert cache.get("b") == 2
