"""Shared fixtures for isolated unit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.unit.support.test_fakes import FakeFileTree


@pytest.fixture
def unit_files(tmp_path: Path) -> FakeFileTree:
    """Return a temporary synthetic file tree."""
    return FakeFileTree(tmp_path)
