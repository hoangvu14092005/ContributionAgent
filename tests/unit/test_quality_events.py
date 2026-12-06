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
