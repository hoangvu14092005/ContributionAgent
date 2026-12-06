"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_blank_tool_identity_is_not_registered() -> None:
    from types import SimpleNamespace

    import pytest

    from contribai.tools.protocol import ToolRegistry

    registry = ToolRegistry()
    with pytest.raises(ValueError):
        registry.register(SimpleNamespace(name=" ", description="fixture"))
    assert registry.list_tools() == []


async def test_tool_returning_none_cannot_be_reported_as_success() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import ToolRegistry, ToolResult

    registry = ToolRegistry()
    registry.register(
        SimpleNamespace(name="bad", description="fixture", execute=AsyncMock(return_value=None))
    )
    result = await registry.execute("bad")
    assert isinstance(result, ToolResult)
    assert not result.success
