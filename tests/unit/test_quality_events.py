"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


async def test_zero_history_still_delivers_events() -> None:
    from unittest.mock import AsyncMock

    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus(max_history=0)
    handler = AsyncMock()
    bus.subscribe_all(handler)
    await bus.emit(Event(type=EventType.PIPELINE_START))
    assert bus.history() == []
    handler.assert_awaited_once()


async def test_zero_query_limit_does_not_return_all_history() -> None:
    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus()
    await bus.emit(Event(type=EventType.PIPELINE_START))
    assert bus.history(limit=0) == []


def test_history_capacity_rejects_invalid_slicing_values() -> None:
    import pytest

    from contribai.core.events import EventBus

    for capacity in (-1, True, 1.5):
        with pytest.raises(ValueError):
            EventBus(max_history=capacity)


async def test_history_limit_cannot_reverse_or_disable_the_requested_bound() -> None:
    import pytest

    from contribai.core.events import EventBus

    for limit in (-1, True, 1.5):
        with pytest.raises(ValueError):
            EventBus().history(limit=limit)


async def test_subscription_added_during_delivery_starts_with_next_event() -> None:
    from unittest.mock import AsyncMock

    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus()
    later = AsyncMock()

    async def subscribe_later(event: Event) -> None:
        bus.subscribe_all(later)

    bus.subscribe_all(subscribe_later)
    await bus.emit(Event(type=EventType.PIPELINE_START))
    later.assert_not_awaited()
    await bus.emit(Event(type=EventType.PIPELINE_COMPLETE))
    later.assert_awaited_once()


async def test_failing_subscriber_does_not_hide_event_from_next_subscriber() -> None:
    from unittest.mock import AsyncMock

    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus()
    healthy = AsyncMock()
    bus.subscribe_all(AsyncMock(side_effect=RuntimeError("handler failed")))
    bus.subscribe_all(healthy)
    await bus.emit(Event(type=EventType.PIPELINE_ERROR))
    healthy.assert_awaited_once()


async def test_event_cancellation_is_not_logged_as_an_ordinary_failure() -> None:
    import asyncio
    from unittest.mock import AsyncMock

    import pytest

    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus()
    bus.subscribe_all(AsyncMock(side_effect=asyncio.CancelledError()))
    with pytest.raises(asyncio.CancelledError):
        await bus.emit(Event(type=EventType.PIPELINE_START))


async def test_filtered_history_keeps_the_latest_matching_event() -> None:
    from contribai.core.events import Event, EventBus, EventType

    bus = EventBus()
    for kind, number in [
        (EventType.PR_CREATED, 1),
        (EventType.PR_MERGED, 2),
        (EventType.PR_CREATED, 3),
    ]:
        await bus.emit(Event(type=kind, data={"number": number}))
    assert [e.data["number"] for e in bus.history(EventType.PR_CREATED, limit=1)] == [3]


def test_serialized_nested_event_payload_is_detached() -> None:
    from contribai.core.events import Event, EventType

    event = Event(type=EventType.PR_CREATED, data={"files": ["a.py"]})
    encoded = event.to_dict()
    encoded["data"]["files"].append("b.py")
    assert event.data == {"files": ["a.py"]}


def test_events_created_at_the_same_timestamp_have_distinct_ids() -> None:
    from datetime import UTC, datetime
    from unittest.mock import patch

    from contribai.core.events import Event, EventType

    with patch("contribai.core.events.datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 6, tzinfo=UTC)
        first = Event(type=EventType.PR_CREATED)
        second = Event(type=EventType.PR_CREATED)
    assert first.event_id != second.event_id
