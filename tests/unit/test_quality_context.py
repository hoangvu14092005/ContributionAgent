"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_zero_text_budget_does_not_reuse_the_default_budget() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    assert ContextCompressor().compress_text("sensitive context", max_tokens=0) == ""


def test_zero_tail_allocation_never_restores_the_whole_document() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    result = ContextCompressor._truncate_middle("x" * 1000, 150)
    assert len(result) <= 150


def test_long_omission_marker_stays_inside_the_exact_context_budget() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    text = "HEAD" + "x" * 100000 + "TAIL"
    for budget in (0, 1, 60, 100, 150, 200, 500):
        assert len(ContextCompressor._truncate_middle(text, budget)) <= budget
    result = ContextCompressor._truncate_middle(text, 200)
    assert result.startswith("HEAD") and result.endswith("TAIL")


def test_negative_context_budgets_fail_before_content_is_sliced() -> None:
    import pytest

    from contribai.analysis.context_compressor import ContextCompressor

    with pytest.raises(ValueError):
        ContextCompressor(max_context_tokens=-1)
    with pytest.raises(ValueError):
        ContextCompressor().compress_files({"a.py": "body"}, max_per_file_tokens=-1)
    with pytest.raises(ValueError):
        ContextCompressor().compress_text("body", max_tokens=-1)


def test_python_language_hint_case_does_not_leak_implementation_bodies() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    result = ContextCompressor().extract_signatures("def f():\n    secret = 2\n", language="Python")
    assert "def f():" in result
    assert "secret" not in result


def test_file_compression_applies_global_budget_after_individual_caps() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    files = {"a.py": "a" * 8, "b.py": "b" * 8, "c.py": "c" * 8}
    result = ContextCompressor(max_context_tokens=3).compress_files(files)
    assert sum(map(len, result.values())) <= 12
    assert result["a.py"] == files["a.py"]


def test_exact_budget_keeps_unicode_source_unchanged() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    text = "Việt" * 3
    assert ContextCompressor().compress_text(text, max_tokens=3) == text


def test_python_skeleton_preserves_decorated_async_interface() -> None:
    from contribai.analysis.context_compressor import ContextCompressor

    result = ContextCompressor().extract_signatures(
        "@requires_auth\nasync def run():\n    await external()\n"
    )
    assert "@requires_auth" in result
    assert "async def run():" in result
    assert "await external()" not in result


async def test_structured_summary_keeps_continuation_evidence() -> None:
    from unittest.mock import AsyncMock, MagicMock

    from contribai.analysis.context_compressor import ContextCompressor

    llm = AsyncMock()
    llm.set_task = MagicMock()
    llm.complete.return_value = (
        "TASK_OVERVIEW: Review\nIMPORTANT_DISCOVERIES:\n"
        "- validated first case\n- second case remains blocked"
    )
    result = await ContextCompressor.summarize_with_llm("source", llm, max_summary_tokens=1000)
    assert "second case remains blocked" in result
    assert len(result) <= 4000


async def test_empty_model_summary_does_not_replace_context_with_empty_headings() -> None:
    from unittest.mock import AsyncMock, MagicMock

    from contribai.analysis.context_compressor import ContextCompressor

    llm = AsyncMock()
    llm.set_task = MagicMock()
    llm.complete.return_value = ""
    result = await ContextCompressor.summarize_with_llm("Original evidence", llm)
    assert result == "Original evidence"
