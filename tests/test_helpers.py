"""Tests for the helpers module."""

import logging
from pathlib import Path

from helpers import (
    find_heic_files,
    get_output_path,
    log_progress,
    log_summary,
)
from models import ConversionResult


class TestFindHeicFiles:
    """Test find_heic_files function."""

    def test_find_single_file(self, tmp_path):
        """Test finding a single HEIC file."""
        heic_file = tmp_path / "photo.heic"
        heic_file.touch()

        files = find_heic_files([heic_file], output_format=["png"])

        assert len(files) == 1
        assert files[0][0] == heic_file
        assert len(files[0][1]) == 1
        assert files[0][1][0].name == "photo.png"

    def test_find_files_in_directory(self, tmp_path):
        """Test finding HEIC files in a directory."""
        # Create various files
        (tmp_path / "photo1.heic").touch()
        (tmp_path / "photo2.HEIC").touch()
        (tmp_path / "photo3.heif").touch()
        (tmp_path / "photo4.HEIF").touch()
        (tmp_path / "photo5.jpg").touch()  # Should be ignored
        (tmp_path / "document.pdf").touch()  # Should be ignored

        files = find_heic_files([tmp_path], output_format=["png"])

        assert len(files) == 4
        source_names = {f[0].name for f in files}
        assert "photo1.heic" in source_names
        assert "photo2.HEIC" in source_names
        assert "photo3.heif" in source_names
        assert "photo4.HEIF" in source_names
        assert "photo5.jpg" not in source_names
        assert "document.pdf" not in source_names

    def test_find_files_recursive(self, nested_heic_structure):
        """Test finding HEIC files recursively."""
        # Non-recursive finds files in top directory and immediate subdirectories (one level deep)
        files = find_heic_files([nested_heic_structure], output_format=["png"], recursive=False)
        assert len(files) == 4  # file1.heic, file2.HEIC in top, pic1.heif, pic2.HEIF in vacation/

        # Recursive should find all files (same in this case since vacation/ is only one level deep)
        files = find_heic_files([nested_heic_structure], output_format=["png"], recursive=True)
        assert len(files) == 4  # All HEIC/HEIF files

    def test_find_files_process_existing(self, tmp_path):
        """Test processing files that already exist in output."""
        (tmp_path / "photo.heic").touch()

        output_dir = tmp_path.parent / f"{tmp_path.name}_png"
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "photo.png").touch()

        # Without process_existing (default: skip existing)
        files = find_heic_files([tmp_path], output_format=["png"], process_existing=False)
        assert len(files) == 0  # Should skip existing file

        # With process_existing (process even if exists)
        files = find_heic_files([tmp_path], output_format=["png"], process_existing=True)
        assert len(files) == 1  # Should process even if exists

    def test_find_files_custom_output_dir(self, tmp_path):
        """Test finding files with custom output directory."""
        (tmp_path / "photo.heic").touch()
        output_dir = Path("custom_output")

        files = find_heic_files(
            [tmp_path],
            output_format=["jpg"],
            output_dir=output_dir
        )

        assert len(files) == 1
        assert len(files[0][1]) == 1
        assert files[0][1][0].parent == Path("custom_output_jpg")
        assert files[0][1][0].suffix == ".jpg"

    def test_find_files_multiple_paths(self, tmp_path):
        """Test finding files from multiple input paths."""
        dir1 = tmp_path / "dir1"
        dir2 = tmp_path / "dir2"
        dir1.mkdir()
        dir2.mkdir()

        (dir1 / "photo1.heic").touch()
        (dir2 / "photo2.heic").touch()
        file3 = tmp_path / "photo3.heic"
        file3.touch()

        files = find_heic_files([dir1, dir2, file3], output_format=["png"])

        assert len(files) == 3

    def test_find_files_nonexistent_path(self, tmp_path):
        """Test handling of nonexistent paths."""
        nonexistent = tmp_path / "nonexistent"

        files = find_heic_files([nonexistent], output_format=["png"])

        assert len(files) == 0


class TestGetOutputPath:
    """Test get_output_path function."""

    def test_default_output_path(self, tmp_path):
        """Test default output path generation."""
        source = tmp_path / "photos" / "vacation" / "pic.heic"
        base_dir = tmp_path / "photos"

        outputs = get_output_path(source, base_dir, None, ["png"])

        assert len(outputs) == 1
        assert outputs[0].parent == tmp_path / "photos_png" / "vacation"
        assert outputs[0].name == "pic.png"

    def test_output_path_with_custom_dir(self, tmp_path):
        """Test output path with custom directory."""
        source = tmp_path / "photos" / "vacation" / "pic.heic"
        base_dir = tmp_path / "photos"
        output_dir = Path("output")

        outputs = get_output_path(source, base_dir, output_dir, ["png"])

        assert len(outputs) == 1
        # Should preserve relative path structure
        assert outputs[0].parent == Path("output_png") / "vacation"
        assert outputs[0].name == "pic.png"

    def test_output_path_various_formats(self, tmp_path):
        """Test output path for various formats."""
        source = tmp_path / "photo.heic"

        formats = ["png", "webp", "jpg"]
        outputs = get_output_path(source, tmp_path, None, formats)
        assert len(outputs) == 3
        assert outputs[0].suffix == ".png"
        assert outputs[1].suffix == ".webp"
        assert outputs[2].suffix == ".jpg"


class TestLogProgress:
    """Test log_progress function."""

    def test_log_progress_success(self, caplog):
        """Test progress logging for successful conversion."""
        result = ConversionResult(
            source_file=Path("test.heic"),
            success=True
        )

        caplog.set_level(logging.INFO)
        log_progress(1, 10, result)

        assert "[1/10] ✓ test.heic" in caplog.messages

    def test_log_progress_failure(self, caplog):
        """Test progress logging for failed conversion."""
        result = ConversionResult(
            source_file=Path("test.heic"),
            success=False,
            error_message="Conversion failed"
        )

        caplog.set_level(logging.ERROR)
        log_progress(5, 10, result)

        assert "[5/10] ✗ test.heic: Conversion failed" in caplog.messages


class TestLogSummary:
    """Test log_summary function."""

    def test_log_summary(self, caplog):
        """Test summary logging."""
        from models import BatchResults

        batch_results = BatchResults()
        batch_results.success_count = 8
        batch_results.failure_count = 2
        batch_results.total_time = 5.5

        caplog.set_level(logging.INFO)
        log_summary(batch_results)

        assert "Conversion complete in 5.50 seconds" in caplog.messages
        assert "Success: 8" in caplog.messages
        assert "Failed: 2" in caplog.messages
