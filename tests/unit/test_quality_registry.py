"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_agent_registry_rejects_zero_or_noninteger_concurrency() -> None:
    import pytest

    from contribai.agents.registry import AgentRegistry

    for value in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            AgentRegistry(max_concurrent=value)
