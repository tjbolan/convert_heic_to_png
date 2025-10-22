"""Pytest configuration and shared fixtures for tests."""

from pathlib import Path

import pytest


@pytest.fixture
def sample_heic_path(tmp_path: Path) -> Path:
    """Create a mock HEIC file path."""
    heic_file = tmp_path / "sample.heic"
    heic_file.write_bytes(b"mock heic content")
    return heic_file


@pytest.fixture
def sample_heic_files(tmp_path: Path) -> list[Path]:
    """Create multiple mock HEIC files."""
    files = []
    for i in range(3):
        heic_file = tmp_path / f"sample_{i}.heic"
        heic_file.write_bytes(b"mock heic content")
        files.append(heic_file)
    return files


@pytest.fixture
def nested_heic_structure(tmp_path: Path) -> Path:
    """Create a nested directory structure with HEIC files."""
    # Create main directory with files
    (tmp_path / "photos").mkdir()
    (tmp_path / "photos" / "file1.heic").write_bytes(b"mock")
    (tmp_path / "photos" / "file2.HEIC").write_bytes(b"mock")

    # Create subdirectory with files
    (tmp_path / "photos" / "vacation").mkdir()
    (tmp_path / "photos" / "vacation" / "pic1.heif").write_bytes(b"mock")
    (tmp_path / "photos" / "vacation" / "pic2.HEIF").write_bytes(b"mock")

    # Create a non-HEIC file
    (tmp_path / "photos" / "readme.txt").write_text("test")

    return tmp_path / "photos"
