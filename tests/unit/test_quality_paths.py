"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_windows_drive_paths_are_not_repository_relative() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    for path in ("C:/secret.py", "C:secret.py", r"z:\secret.py"):
        assert is_invalid_repository_path(path)


def test_control_characters_cannot_alias_another_repository_path() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    for path in ("a\nb.py", "\tfile.py", "file.py\x7f"):
        assert is_invalid_repository_path(path)


def test_nontext_path_values_are_not_coerced_into_file_names() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    for path in (None, 42, False):
        assert is_invalid_repository_path(path)


def test_windows_alternate_stream_is_not_a_source_file() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    assert is_invalid_repository_path("src/app.py:payload")


def test_protected_metadata_cannot_be_hidden_by_case_or_leading_dot_slash() -> None:
    from contribai.core.path_policy import is_protected_meta_path

    assert is_protected_meta_path("./.GITHUB/CODEOWNERS")
    assert is_protected_meta_path(r".github\SECURITY.md")


def test_backslash_parent_traversal_is_rejected() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    assert is_invalid_repository_path(r"src\..\outside.py")


def test_unicode_source_filename_remains_repository_relative() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    assert not is_invalid_repository_path("nguồn/kiểm_tra.py")


def test_source_module_named_license_is_not_governance_metadata() -> None:
    from contribai.core.path_policy import is_protected_meta_path

    assert not is_protected_meta_path("src/license.py")
    assert not is_protected_meta_path("src/CODEOWNERS.py")


def test_absolute_paths_cannot_enter_the_repository_change_set() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    assert is_invalid_repository_path("/etc/source.py")
    assert is_invalid_repository_path("\\server\\share\\source.py")


def test_all_declared_protected_paths_remain_protected() -> None:
    from contribai.core.path_policy import PROTECTED_META_FILES, is_protected_meta_path

    assert PROTECTED_META_FILES
    for path in PROTECTED_META_FILES:
        assert is_protected_meta_path(path)
