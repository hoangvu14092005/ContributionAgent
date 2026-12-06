"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_bom_prefixed_skill_still_has_metadata() -> None:
    from contribai.agents.skill_loader import _parse_frontmatter

    metadata, body = _parse_frontmatter("\ufeff---\nname: local\n---\nInstructions")
    assert metadata["name"] == "local"
    assert body == "Instructions"
