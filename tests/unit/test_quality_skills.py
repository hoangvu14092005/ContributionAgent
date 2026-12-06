"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_bom_prefixed_skill_still_has_metadata() -> None:
    from contribai.agents.skill_loader import _parse_frontmatter

    metadata, body = _parse_frontmatter("\ufeff---\nname: local\n---\nInstructions")
    assert metadata["name"] == "local"
    assert body == "Instructions"


def test_frontmatter_only_skill_does_not_need_a_final_newline() -> None:
    from contribai.agents.skill_loader import _parse_frontmatter

    metadata, body = _parse_frontmatter("---\nname: local\n---")
    assert metadata == {"name": "local"}
    assert body == ""


def test_non_utf8_skill_does_not_prevent_loading_a_valid_neighbor(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    folder = tmp_path / "agents"
    folder.mkdir()
    (folder / "broken.md").write_bytes(b"\xff")
    (folder / "valid.md").write_text("---\ndescription: Valid\n---\nbody", encoding="utf-8")
    assert [s.name for s in SkillLoader(tmp_path).list_all()] == ["valid"]


def test_false_scalar_or_empty_sequence_is_not_a_metadata_mapping() -> None:
    import pytest

    from contribai.agents.skill_loader import SkillParseError, _parse_frontmatter

    for value in ("false", "0", "[]"):
        with pytest.raises(SkillParseError):
            _parse_frontmatter(f"---\n{value}\n---\nbody")


def test_nontext_metadata_key_is_not_a_discoverable_skill_field() -> None:
    import pytest

    from contribai.agents.skill_loader import SkillParseError, _parse_frontmatter

    with pytest.raises(SkillParseError):
        _parse_frontmatter("---\n1: value\n---\nbody")


def test_explicit_trigger_whitespace_does_not_hide_the_requested_skill(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    folder = tmp_path / "workflows"
    folder.mkdir()
    (folder / "review.md").write_text('---\ntrigger: "/review"\n---\nbody', encoding="utf-8")
    found = SkillLoader(tmp_path).find_by_trigger(" /REVIEW ")
    assert found is not None
    assert found.file_path.stem == "review"


def test_unicode_casefold_matches_german_skill_descriptions(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    folder = tmp_path / "knowledge"
    folder.mkdir()
    (folder / "road.md").write_text("---\ndescription: Straße\n---\nbody", encoding="utf-8")
    assert len(SkillLoader(tmp_path).search("STRASSE")) == 1


def test_declared_name_can_be_used_for_direct_skill_lookup(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    folder = tmp_path / "agents"
    folder.mkdir()
    (folder / "filename.md").write_text("---\nname: declared-name\n---\nbody", encoding="utf-8")
    loader = SkillLoader(tmp_path)
    assert loader.find_by_name("declared-name") == loader.find_by_name("filename")
    assert loader.find_by_name("declared-name") is not None


def test_invalid_skill_inputs_cannot_be_treated_as_required_parameters() -> None:
    import pytest

    from contribai.agents.skill_loader import SkillParseError, _parse_inputs

    for fields in (
        [{"name": ""}],
        [{"name": "x", "required": "false"}],
        [{"name": "x"}, {"name": "x"}],
    ):
        with pytest.raises(SkillParseError):
            _parse_inputs(fields)


def test_structured_and_list_input_contracts_agree() -> None:
    from contribai.agents.skill_loader import _parse_inputs

    first = _parse_inputs(
        {"path": {"type": "string", "required": False, "description": "Source path"}}
    )
    second = _parse_inputs(
        [{"name": "path", "type": "string", "required": False, "description": "Source path"}]
    )
    assert first == second
    assert first[0].required is False


def test_unrelated_markdown_does_not_become_an_agent_skill(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "unrelated.md").write_text("body", encoding="utf-8")
    assert SkillLoader(tmp_path).list_all() == []


def test_explicit_parse_outside_discovery_root_does_not_import_a_skill(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    outside = tmp_path / "outside.md"
    outside.write_text("---\nname: foreign\n---\nbody", encoding="utf-8")
    assert SkillLoader(tmp_path / "configured")._parse_file(outside) is None


def test_bad_yaml_is_skipped_while_valid_workflows_survive(tmp_path) -> None:
    from contribai.agents.skill_loader import SkillLoader

    folder = tmp_path / "workflows"
    folder.mkdir()
    (folder / "bad.md").write_text("---\nname: [\n---\nbody", encoding="utf-8")
    (folder / "good.md").write_text("---\nname: good\n---\nbody", encoding="utf-8")
    assert [s.name for s in SkillLoader(tmp_path).list_all()] == ["good"]


def test_yaml_code_example_is_body_not_frontmatter() -> None:
    from contribai.agents.skill_loader import _parse_frontmatter

    text = "```yaml\ntrigger: /not-active\n```"
    metadata, body = _parse_frontmatter(text)
    assert metadata == {}
    assert body == text


def test_parsed_input_contract_does_not_alias_the_raw_list() -> None:
    from contribai.agents.skill_loader import _parse_inputs

    raw = [{"name": "path", "required": False}]
    parsed = _parse_inputs(raw)
    raw[0]["required"] = True
    raw.append({"name": "extra"})
    assert len(parsed) == 1
    assert parsed[0].required is False
