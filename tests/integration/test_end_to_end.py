"""End-to-end integration tests for the HEIC converter."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

from core import HeicConverter, run
from main import main


class TestEndToEndWorkflow:
    """Test complete conversion workflows."""

    def test_single_file_conversion(self, monkeypatch, sample_heic_path):
        """Test converting a single HEIC file."""
        # Mock the actual conversion since we don't have real HEIC files
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        def mock_convert(_self, target, **_kwargs):
            target.write_text("fake png data")
            return Mock(
                success=True,
                source_file=sample_heic_path,
                output_file=target,
                processing_time=0.1,
                strip_metadata=False
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_path],
            output_format=["png"],
            output_dir=Path("output")
        )

        assert result == 0

    def test_directory_conversion(self, nested_heic_structure, monkeypatch):
        """Test converting all HEIC files in a directory."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        convert_count = 0
        def mock_convert(_self, source, target, **_kwargs):
            nonlocal convert_count
            convert_count += 1
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target,
                processing_time=0.1
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[nested_heic_structure],
            output_format=["jpg"],
            recursive=True
        )

        assert result == 0
        # Should have been called for each HEIC/HEIF file
        assert convert_count == 4

    def test_sequential_batch_conversion(self, sample_heic_files, monkeypatch):
        """Test sequential batch conversion (non-default behavior)."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        convert_count = 0
        def mock_convert(_self, source, target, **_kwargs):
            nonlocal convert_count
            convert_count += 1
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target,
                processing_time=0.05
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_files[0].parent],
            output_format=["png"],
            parallel=1  # Test sequential processing (non-default)
        )

        assert result == 0
        assert convert_count == 3

    def test_conversion_with_resize(self, sample_heic_path, monkeypatch):
        """Test conversion with image resizing."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        captured_kwargs = {}
        def mock_convert(_self, source, target, **kwargs):
            captured_kwargs.update(kwargs)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_path],
            output_format=["png"],
            resize=800
        )

        assert captured_kwargs["resize"] == 800
        assert result == 0

    def test_skip_existing_files(self, tmp_path, sample_heic_path, monkeypatch):
        """Test skipping files that already exist."""
        output_dir = tmp_path.parent / f"{tmp_path.name}_png"
        output_dir.mkdir()
        existing_file = output_dir / "sample.png"
        original_content = "original existing content - should not be overwritten"
        existing_file.write_text(original_content)

        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        convert_called = False
        def mock_convert(_self, source, target, **_kwargs):
            nonlocal convert_called
            convert_called = True
            # This should NOT be written if skip_existing works properly
            target.write_text("new converted content - should not appear")
            return Mock(
                success=True,
                source_file=source,
                output_file=target
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_path],
            output_format=["png"],
            process_existing=False
        )

        assert convert_called == False
        assert existing_file.read_text() == original_content
        assert result == 0

    def test_error_handling_and_logging(self, sample_heic_files, monkeypatch):
        """Test error handling and error log generation."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        convert_results = [
            Mock(success=True, source_file=sample_heic_files[0]),
            Mock(
                success=False,
                source_file=sample_heic_files[1],
                error_message="Conversion failed",
                output_file=None
            ),
            Mock(success=True, source_file=sample_heic_files[2])
        ]
        convert_iter = iter(convert_results)

        def mock_convert(_self, target, **_kwargs):
            result = next(convert_iter)
            if result.success:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("fake image data")
            return result
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_files[0].parent],
            output_format=["png"]
        )

        assert result == 1

    def test_metadata_preservation(self, sample_heic_path, monkeypatch):
        """Test metadata preservation during conversion."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        captured_kwargs = {} # type: ignore[var-annotated]
        def mock_convert(_self, source, target, **kwargs):
            captured_kwargs.clear()
            captured_kwargs.update(kwargs)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target,
                metadata_preserved=True
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        # Test with metadata preservation (default)
        run(paths=[sample_heic_path], output_format=["png"], process_existing=True)
        assert captured_kwargs.get("strip_metadata", False) is False

        # Test with metadata stripping - force processing existing files
        captured_kwargs.clear()
        run(paths=[sample_heic_path], output_format=["png"], strip_metadata=True, process_existing=True)
        assert captured_kwargs.get("strip_metadata", False) is True

    def test_different_output_formats(self, sample_heic_path, monkeypatch):
        """Test conversion to different output formats."""
        formats = ["png", "jpg", "webp"]

        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        captured_formats = []
        def mock_convert(_self, source, target, fmt, **_kwargs):
            captured_formats.append(fmt)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        result = run(
            paths=[sample_heic_path],
            output_format=formats
        )

        assert result == 0
        assert captured_formats == formats

    def test_quality_settings(self, sample_heic_path, monkeypatch):
        """Test quality settings for JPEG/WebP conversion."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        captured_kwargs = {} # type: ignore[var-annotated]
        def mock_convert(_self, source, target, **kwargs):
            captured_kwargs.clear()
            captured_kwargs.update(kwargs)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("fake image data")
            return Mock(
                success=True,
                source_file=source,
                output_file=target
            )
        monkeypatch.setattr("backends.PillowHeifBackend.convert", mock_convert)

        # Test JPEG with quality
        run(
            paths=[sample_heic_path],
            output_format=["jpg"],
            quality=85
        )
        assert captured_kwargs["quality"] == 85

        # Test WebP with quality
        run(
            paths=[sample_heic_path],
            output_format=["webp"],
            quality=75
        )
        assert captured_kwargs["quality"] == 75


class TestCLIIntegration:
    """Test command-line interface integration."""

    def test_cli_help_output(self):
        """Test CLI help output."""
        result = subprocess.run(  # noqa: S603
            [sys.executable, "main.py", "--help"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "Convert HEIC images" in result.stdout
        assert "--format" in result.stdout
        assert "--quality" in result.stdout

    def test_cli_basic_conversion(self, monkeypatch):
        """Test basic CLI conversion."""
        captured_kwargs = {}
        def mock_run(*_args, **kwargs):
            captured_kwargs.update(kwargs)
            return 0

        monkeypatch.setattr("main.run", mock_run)

        result = main(["test.heic"])

        assert result == 0
        assert captured_kwargs["paths"] == [Path("test.heic")]

    def test_cli_with_all_options(self, monkeypatch):
        """Test CLI with all options."""
        captured_kwargs = {}
        def mock_run(*_args, **kwargs):
            captured_kwargs.update(kwargs)
            return 0

        monkeypatch.setattr("main.run", mock_run)

        result = main([
            "input_dir",
            "-f", "jpeg",
            "-q", "90",
            "-o", "output_dir",
            "-r",
            "-p", "8",
            "--resize", "1920",
            "--process-existing",
            "--strip-metadata",
            "-v"
        ])

        assert result == 0
        assert captured_kwargs["output_format"] == ["jpg"]  # normalized from jpeg
        assert captured_kwargs["quality"] == 90
        assert captured_kwargs["output_dir"] == Path("output_dir")
        assert captured_kwargs["recursive"] is True
        assert captured_kwargs["parallel"] == 8
        assert captured_kwargs["resize"] == 1920
        assert captured_kwargs["process_existing"] is True
        assert captured_kwargs["strip_metadata"] is True
        assert captured_kwargs["verbose"] is True


class TestBackendSelection:
    """Test automatic backend selection."""

    def test_prefer_sips_on_macos(self, monkeypatch):
        """Test that sips backend is preferred on macOS when available."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: True)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        converter = HeicConverter(output_format=["png"])

        # Should have both backends, but sips should be first
        assert len(converter.backends) == 2
        assert converter.backends[0].name == "sips"

    def test_fallback_to_pillow(self, monkeypatch):
        """Test fallback to pillow-heif when sips not available."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        converter = HeicConverter(output_format=["png"])

        assert len(converter.backends) == 1
        assert converter.backends[0].name == "pillow-heif"

    def test_no_backend_available(self, monkeypatch):
        """Test handling when no backend is available."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: False)

        converter = HeicConverter(output_format=["png"])

        assert len(converter.backends) == 0


class TestPerformance:
    """Test performance-related features."""

    def test_parallel_processing(self, sample_heic_files, monkeypatch):
        """Test that parallel processing uses multiple workers."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        mock_executor = Mock()
        mock_executor.__enter__ = Mock(return_value=mock_executor)
        mock_executor.__exit__ = Mock(return_value=None)

        executor_kwargs = {}
        def mock_executor_cls(**kwargs):
            executor_kwargs.update(kwargs)
            return mock_executor

        monkeypatch.setattr("concurrent.futures.ThreadPoolExecutor", mock_executor_cls)

        mock_future = Mock()
        mock_future.result.return_value = [Mock(success=True)]
        mock_executor.submit.return_value = mock_future

        monkeypatch.setattr("concurrent.futures.as_completed", lambda futures: futures)

        converter = HeicConverter(output_format=["png"], parallel_workers=8)
        converter.convert_batch(
            [(f, [f.with_suffix(".png")]) for f in sample_heic_files],
            parallel=True
        )

        assert executor_kwargs["max_workers"] == 8

    def test_sequential_processing(self, sample_heic_files, monkeypatch):
        """Test sequential processing when parallel=1."""
        monkeypatch.setattr("backends.SipsBackend.check_availability", lambda _: False)
        monkeypatch.setattr("backends.PillowHeifBackend.check_availability", lambda _: True)

        converter = HeicConverter(output_format=["png"], parallel_workers=1)

        convert_count = 0
        def mock_convert_file(_source, targets):
            nonlocal convert_count
            convert_count += 1
            return [Mock(success=True) for _ in targets]

        monkeypatch.setattr(converter, "convert_file", mock_convert_file)

        converter.convert_batch(
            [(f, [f.with_suffix(".png")]) for f in sample_heic_files],
            parallel=False
        )

        assert convert_count == 3
