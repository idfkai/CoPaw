# -*- coding: utf-8 -*-
"""Tests for AgentMdManager path safety and file operations."""
from __future__ import annotations

import pytest

from copaw.agents.memory.agent_md_manager import AgentMdManager


# ---------------------------------------------------------------------------
# _safe_filename
# ---------------------------------------------------------------------------


def test_safe_filename_plain_name() -> None:
    """Plain filenames are returned unchanged."""
    assert AgentMdManager._safe_filename("notes.md") == "notes.md"


def test_safe_filename_no_extension() -> None:
    """Names without extension are returned unchanged (extension added later)."""
    assert AgentMdManager._safe_filename("notes") == "notes"


def test_safe_filename_unix_traversal() -> None:
    """Unix-style path traversal is stripped to the bare filename."""
    assert AgentMdManager._safe_filename("../../etc/passwd") == "passwd"


def test_safe_filename_unix_subdir() -> None:
    """Unix subdir prefix is stripped; only the basename is kept."""
    assert AgentMdManager._safe_filename("subdir/notes.md") == "notes.md"


def test_safe_filename_windows_absolute() -> None:
    """Windows absolute paths are reduced to the filename only."""
    assert (
        AgentMdManager._safe_filename("C:\\Users\\user\\Documents\\notes.md")
        == "notes.md"
    )


def test_safe_filename_windows_relative() -> None:
    """Windows-style relative paths are reduced to the filename only."""
    assert (
        AgentMdManager._safe_filename("subdir\\notes.md") == "notes.md"
    )


def test_safe_filename_windows_traversal() -> None:
    """Windows path traversal is stripped to the bare filename."""
    assert (
        AgentMdManager._safe_filename("..\\..\\secret.md") == "secret.md"
    )


# ---------------------------------------------------------------------------
# read / write operations stay within the working directory
# ---------------------------------------------------------------------------


def test_write_and_read_working_md(tmp_path) -> None:
    """write_working_md followed by read_working_md round-trips correctly."""
    manager = AgentMdManager(working_dir=tmp_path)
    manager.write_working_md("test", "# Hello")
    content = manager.read_working_md("test")
    assert content == "# Hello"
    assert (tmp_path / "test.md").exists()


def test_write_and_read_memory_md(tmp_path) -> None:
    """write_memory_md followed by read_memory_md round-trips correctly."""
    manager = AgentMdManager(working_dir=tmp_path)
    manager.write_memory_md("mem", "# Memory")
    content = manager.read_memory_md("mem")
    assert content == "# Memory"
    assert (tmp_path / "memory" / "mem.md").exists()


def test_read_working_md_traversal_is_contained(tmp_path) -> None:
    """Path traversal in md_name cannot escape the working directory."""
    manager = AgentMdManager(working_dir=tmp_path)
    # Create a file that the traversal would try to reach
    outside = tmp_path.parent / "secret.md"
    outside.write_text("secret content", encoding="utf-8")

    # The traversal is sanitised to "secret.md", which does not exist inside
    # the working directory, so a FileNotFoundError is raised.
    with pytest.raises(FileNotFoundError):
        manager.read_working_md("../secret")


def test_write_working_md_traversal_is_contained(tmp_path) -> None:
    """Path traversal in md_name for writes cannot escape the working dir."""
    working_dir = tmp_path / "workdir"
    manager = AgentMdManager(working_dir=working_dir)
    manager.write_working_md("../../../secret", "should not escape")
    # File must land inside the working directory, not outside it
    assert (working_dir / "secret.md").exists()
    # Must NOT have escaped to the tmp_path level or above
    assert not (tmp_path / "secret.md").exists()


def test_read_working_md_windows_path_is_contained(tmp_path) -> None:
    """Windows-style absolute path in md_name is reduced to the filename."""
    manager = AgentMdManager(working_dir=tmp_path)
    # Write the file using the plain name so we know what to expect
    manager.write_working_md("notes", "# Notes")
    # Providing a Windows-style absolute path still reads from working dir
    content = manager.read_working_md("C:\\Users\\user\\notes.md")
    assert content == "# Notes"


def test_list_working_mds(tmp_path) -> None:
    """list_working_mds returns entries for all .md files in working dir."""
    manager = AgentMdManager(working_dir=tmp_path)
    manager.write_working_md("alpha", "A")
    manager.write_working_md("beta", "B")
    files = manager.list_working_mds()
    names = {f["filename"] for f in files}
    assert names == {"alpha.md", "beta.md"}


def test_list_memory_mds(tmp_path) -> None:
    """list_memory_mds returns entries for all .md files in memory dir."""
    manager = AgentMdManager(working_dir=tmp_path)
    manager.write_memory_md("mem1", "M1")
    manager.write_memory_md("mem2", "M2")
    files = manager.list_memory_mds()
    names = {f["filename"] for f in files}
    assert names == {"mem1.md", "mem2.md"}
