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


async def test_agent_execution_respects_context_deadline() -> None:
    import asyncio
    from types import SimpleNamespace

    import pytest

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    async def slow(ctx: AgentContext) -> dict:
        await asyncio.sleep(1)
        return {}

    registry = AgentRegistry()
    registry.register(SimpleNamespace(role=AgentRole.ANALYZER, description="fixture", execute=slow))
    with pytest.raises(TimeoutError):
        await registry.execute(
            AgentRole.ANALYZER, AgentContext(role=AgentRole.ANALYZER, max_duration_sec=0.01)
        )


async def test_parallel_agent_cancellation_is_not_a_success_payload() -> None:
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import pytest

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    registry = AgentRegistry()
    registry.register(
        SimpleNamespace(
            role=AgentRole.ANALYZER,
            description="fixture",
            execute=AsyncMock(side_effect=asyncio.CancelledError()),
        )
    )
    with pytest.raises(asyncio.CancelledError):
        await registry.execute_parallel(
            [(AgentRole.ANALYZER, AgentContext(role=AgentRole.ANALYZER))]
        )


async def test_parallel_results_follow_input_order() -> None:
    import asyncio
    from types import SimpleNamespace

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    async def execute(ctx: AgentContext) -> dict:
        if ctx.data["id"] == 1:
            await asyncio.sleep(0.01)
        return {"id": ctx.data["id"]}

    registry = AgentRegistry()
    registry.register(
        SimpleNamespace(role=AgentRole.ANALYZER, description="fixture", execute=execute)
    )
    tasks = [
        (AgentRole.ANALYZER, AgentContext(role=AgentRole.ANALYZER, data={"id": i})) for i in (1, 2)
    ]
    assert await registry.execute_parallel(tasks) == [{"id": 1}, {"id": 2}]


async def test_parallel_failure_does_not_discard_healthy_agent_result() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    registry = AgentRegistry()
    registry.register(
        SimpleNamespace(
            role=AgentRole.ANALYZER,
            description="fixture",
            execute=AsyncMock(side_effect=RuntimeError("failed")),
        )
    )
    registry.register(
        SimpleNamespace(
            role=AgentRole.GENERATOR,
            description="fixture",
            execute=AsyncMock(return_value={"ok": True}),
        )
    )
    result = await registry.execute_parallel(
        [(r, AgentContext(role=r)) for r in (AgentRole.ANALYZER, AgentRole.GENERATOR)]
    )
    assert result[0]["role"] == "analyzer"
    assert result[1] == {"ok": True}


async def test_parallel_execution_never_exceeds_registry_capacity() -> None:
    import asyncio
    from types import SimpleNamespace

    from contribai.agents.registry import AgentContext, AgentRegistry, AgentRole

    active = 0
    peak = 0

    async def execute(ctx: AgentContext) -> dict:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0)
        active -= 1
        return {}

    registry = AgentRegistry(max_concurrent=2)
    registry.register(
        SimpleNamespace(role=AgentRole.ANALYZER, description="fixture", execute=execute)
    )
    await registry.execute_parallel(
        [(AgentRole.ANALYZER, AgentContext(role=AgentRole.ANALYZER)) for _ in range(8)]
    )
    assert peak <= 2


async def test_analyzer_missing_repository_does_not_call_the_analyzer() -> None:
    from unittest.mock import AsyncMock

    from contribai.agents.registry import AgentContext, AgentRole, AnalyzerAgent

    analyzer = AsyncMock()
    result = await AnalyzerAgent().execute(
        AgentContext(role=AgentRole.ANALYZER, data={"analyzer": analyzer})
    )
    assert "error" in result
    analyzer.analyze.assert_not_awaited()


async def test_generator_counts_only_actual_contributions() -> None:
    from unittest.mock import AsyncMock

    from contribai.agents.registry import AgentContext, AgentRole, GeneratorAgent

    generator = AsyncMock()
    generator.generate.side_effect = [None, "actual-change"]
    result = await GeneratorAgent().execute(
        AgentContext(role=AgentRole.GENERATOR, data={"generator": generator, "findings": [1, 2]})
    )
    assert result == {"contributions": ["actual-change"], "count": 1}


async def test_issue_solver_does_not_process_beyond_the_requested_limit() -> None:
    from unittest.mock import AsyncMock

    from contribai.agents.registry import AgentContext, AgentRole, IssueSolverAgent

    solver = AsyncMock()
    solver.solve_issue.return_value = "change"
    result = await IssueSolverAgent().execute(
        AgentContext(
            role=AgentRole.ISSUE_SOLVER,
            data={"solver": solver, "issues": [1, 2, 3], "max_issues": 2},
        )
    )
    assert result["solved"] == 2
    assert solver.solve_issue.await_count == 2
