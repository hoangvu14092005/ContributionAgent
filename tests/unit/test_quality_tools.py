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
