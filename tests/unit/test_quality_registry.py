"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_agent_registry_rejects_zero_or_noninteger_concurrency() -> None:
    import pytest

    from contribai.agents.registry import AgentRegistry

    for value in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            AgentRegistry(max_concurrent=value)


async def test_agent_does_not_run_with_a_different_roles_context() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import pytest

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    registry = AgentRegistry()
    execute = AsyncMock(return_value={})
    registry.register(
        SimpleNamespace(role=AgentRole.ANALYZER, description="fixture", execute=execute)
    )
    with pytest.raises(ValueError):
        await registry.execute(AgentRole.ANALYZER, AgentContext(role=AgentRole.GENERATOR))
    execute.assert_not_awaited()
