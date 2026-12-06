"""Focused regression cases for existing ContribAI behavior."""

from __future__ import annotations


def test_windows_drive_paths_are_not_repository_relative() -> None:
    from contribai.core.path_policy import is_invalid_repository_path

    for path in ("C:/secret.py", "C:secret.py", r"z:\secret.py"):
        assert is_invalid_repository_path(path)
