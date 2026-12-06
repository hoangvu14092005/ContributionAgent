"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def _report(**changes):
    from contribai.verification.models import VerificationReport, VerificationStatus

    fields = dict(
        status=VerificationStatus.PASSED,
        baseline_passed=True,
        syntax_passed=True,
        tests_passed=True,
        lint_passed=True,
        typecheck_passed=True,
        security_passed=True,
        quality_score=1.0,
        tests_run=1,
        tests_failed=0,
        evidence=(),
    )
    fields.update(changes)
    return VerificationReport(**fields)


def test_invalid_evidence_duration_cannot_enter_a_verification_receipt() -> None:
    import pytest

    from contribai.verification.models import VerificationEvidence

    for duration in (float("nan"), float("inf"), -1):
        with pytest.raises(ValueError):
            VerificationEvidence(
                check="test", passed=True, status="VERIFIED", duration_sec=duration
            )


def test_nonfinite_cost_cannot_influence_candidate_ranking() -> None:
    import pytest

    for cost in (float("nan"), float("inf"), -1):
        with pytest.raises(ValueError):
            _report(cost_usd=cost)


def test_fractional_or_boolean_test_counts_are_not_execution_evidence() -> None:
    import pytest

    for count in (True, 1.5):
        with pytest.raises(ValueError):
            _report(tests_run=count)


def test_changed_execution_output_invalidates_verification_identity() -> None:
    from contribai.verification.models import VerificationEvidence

    first = _report(
        evidence=(
            VerificationEvidence(
                check="test", passed=True, status="VERIFIED", output="case A passed"
            ),
        )
    )
    second = _report(
        evidence=(
            VerificationEvidence(
                check="test", passed=True, status="VERIFIED", output="case B passed"
            ),
        )
    )
    assert first.verification_id != second.verification_id


def test_candidate_cannot_receive_another_patchs_verification_report() -> None:
    import pytest

    from contribai.engines.candidates import CandidateSet, PatchCandidate
    from contribai.verification.ranker import CandidateRanker

    candidate = PatchCandidate(
        attempt_id="attempt", base_sha="base", patch="patch bytes", changed_files=("a.py",)
    )
    report = _report(candidate_hash="f" * 64)
    with pytest.raises(ValueError):
        CandidateRanker().rank(
            CandidateSet.from_candidates([candidate]), {candidate.patch_sha256: report}
        )
