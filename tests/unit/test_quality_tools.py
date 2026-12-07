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


async def test_unknown_tool_does_not_fall_back_to_another_capability() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import ToolRegistry

    registered = AsyncMock()
    registry = ToolRegistry()
    registry.register(SimpleNamespace(name="read", description="fixture", execute=registered))
    result = await registry.execute("publish")
    assert not result.success
    registered.assert_not_awaited()


async def test_tool_exception_returns_failure_without_fake_data() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import ToolRegistry

    registry = ToolRegistry()
    registry.register(
        SimpleNamespace(
            name="broken",
            description="fixture",
            execute=AsyncMock(side_effect=RuntimeError("offline")),
        )
    )
    result = await registry.execute("broken")
    assert not result.success and result.data is None
    assert "offline" in result.error


async def test_tool_cancellation_propagates_to_the_caller() -> None:
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import pytest

    from contribai.tools.protocol import ToolRegistry

    registry = ToolRegistry()
    registry.register(
        SimpleNamespace(
            name="cancel",
            description="fixture",
            execute=AsyncMock(side_effect=asyncio.CancelledError()),
        )
    )
    with pytest.raises(asyncio.CancelledError):
        await registry.execute("cancel")


async def test_github_tool_never_calls_direct_pr_creation() -> None:
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import GitHubTool

    client = AsyncMock()
    result = await GitHubTool(client).execute(action="create_pr", owner="owner", repo="repo")
    assert not result.success
    client.create_pull_request.assert_not_awaited()


async def test_missing_github_content_is_not_a_successful_read() -> None:
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import GitHubTool

    client = AsyncMock()
    client.get_file_content.return_value = None
    result = await GitHubTool(client).execute(
        action="get_file", owner="o", repo="r", path="gone.py"
    )
    assert not result.success


async def test_empty_file_content_remains_a_successful_read() -> None:
    from unittest.mock import AsyncMock

    from contribai.tools.protocol import GitHubTool

    client = AsyncMock()
    client.get_file_content.return_value = ""
    result = await GitHubTool(client).execute(
        action="get_file", owner="o", repo="r", path="empty.py"
    )
    assert result.success and result.data == ""


async def test_llm_tool_uses_the_real_provider_keyword_contract() -> None:
    from contribai.tools.protocol import LLMTool

    class Provider:
        async def complete(self, prompt: str, *, system: str | None = None) -> str:
            return f"{system}:{prompt}"

    result = await LLMTool(Provider()).execute(prompt="request", system="instruction")
    assert result.success
    assert result.data == "instruction:request"


def test_tool_registration_does_not_leak_to_another_registry() -> None:
    from types import SimpleNamespace

    from contribai.tools.protocol import ToolRegistry

    first, second = ToolRegistry(), ToolRegistry()
    first.register(SimpleNamespace(name="read", description="fixture"))
    assert first.has("read")
    assert not second.has("read")
