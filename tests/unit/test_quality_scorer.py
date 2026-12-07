"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def _contribution():
    from contribai.core.models import Contribution, ContributionType, FileChange, Finding, Severity

    return Contribution(
        finding=Finding(
            type=ContributionType.CODE_QUALITY,
            severity=Severity.MEDIUM,
            title="Fix result",
            description="Correct the observed return value",
            file_path="a.py",
        ),
        contribution_type=ContributionType.CODE_QUALITY,
        title="Fix result",
        description="Correct the return value while preserving the public interface.",
        changes=[
            FileChange(
                path="a.py",
                original_content="def f():\n    return False\n",
                new_content="def f():\n    return True\n",
            )
        ],
        commit_message="fix: return the expected result",
    )


def test_whitespace_commit_message_is_not_descriptive() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.commit_message = " " * 100
    assert not QualityScorer()._check_commit_message(contribution).passed


def test_whitespace_description_does_not_satisfy_review_context() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.description = " " * 100
    assert not QualityScorer()._check_description(contribution).passed


def test_identical_file_content_is_not_a_meaningful_change() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.changes[0].new_content = contribution.changes[0].original_content
    assert not QualityScorer()._check_has_changes(contribution).passed


def test_noop_cannot_pass_the_overall_quality_gate() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.changes[0].new_content = contribution.changes[0].original_content
    assert not QualityScorer().evaluate(contribution).passed


def test_quality_threshold_rejects_nonfinite_or_out_of_range_values() -> None:
    import pytest

    from contribai.generator.scorer import QualityScorer

    for value in (float("nan"), float("inf"), -0.1, 1.1):
        with pytest.raises(ValueError):
            QualityScorer(min_score=value)


def test_deleting_an_existing_file_is_not_an_empty_contribution() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.changes[0].is_deleted = True
    contribution.changes[0].new_content = ""
    assert QualityScorer()._check_has_changes(contribution).passed


def test_unrelated_file_does_not_resolve_the_reported_finding() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.changes[0].path = "unrelated.py"
    assert not QualityScorer()._check_file_coherence(contribution).passed


def test_broad_changes_receive_a_minimality_penalty() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    contribution.changes = [
        contribution.changes[0].model_copy(
            update={
                "path": f"module{i}.py",
                "original_content": "x = 1\n" * 100,
                "new_content": "x = 1\n" * 99 + "x = 2\n",
            }
        )
        for i in range(12)
    ]
    result = QualityScorer()._check_minimalism(contribution)
    assert result.score < 1
    assert "files" in result.reason


def test_normalized_score_cannot_exceed_the_public_zero_to_one_scale() -> None:
    from contribai.generator.scorer import QualityReport

    assert QualityReport(score=3, passed=True, checks={}).normalized_score == 1
    assert QualityReport(score=-2, passed=False, checks={}).normalized_score == 0


def test_scoring_does_not_rewrite_the_contribution_under_review() -> None:
    from contribai.generator.scorer import QualityScorer

    contribution = _contribution()
    before = contribution.model_dump()
    QualityScorer().evaluate(contribution)
    assert contribution.model_dump() == before
