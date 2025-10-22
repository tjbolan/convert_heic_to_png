"""Tests for the core module."""

import logging
from pathlib import Path

from core import HeicConverter, run
from models import ConversionResult


class TestRunFunction:
    """Test the main run function."""

    def test_run_no_backend_available(self, mocker, caplog):
        """Test run when no conversion backend is available."""
        mock_converter = mocker.create_autospec(HeicConverter, instance=True)
        mock_converter.backends = []

        mocker.patch("core.HeicConverter", return_value=mock_converter)
        mocker.patch("core.find_heic_files", return_value=[])

        caplog.set_level(logging.ERROR)
        result = run([Path(".")], output_format=["png"])

        assert result == 1
        assert "No conversion backend available" in caplog.messages

    def test_run_no_files_found(self, mocker, caplog):
        """Test run when no HEIC files are found."""
        mock_converter = mocker.MagicMock()
        mock_converter.backends = [mocker.MagicMock()]

        mocker.patch("core.HeicConverter", return_value=mock_converter)
        mocker.patch("core.find_heic_files", return_value=[])

        caplog.set_level(logging.INFO)
        result = run([Path(".")], output_format=["png"])

        assert result == 0
        assert "No HEIC files found to convert" in caplog.messages

    def test_run_successful_conversion(self, mocker, caplog):
        """Test successful conversion run."""
        mock_converter = mocker.MagicMock()
        mock_converter.backends = [mocker.MagicMock()]

        mock_results = mocker.MagicMock()
        mock_results.success_count = 2
        mock_results.failure_count = 0
        mock_results.total_time = 1.5
        mock_results.get_errors.return_value = []
        mock_converter.convert_batch.return_value = mock_results

        mocker.patch("core.HeicConverter", return_value=mock_converter)
        mocker.patch("core.find_heic_files", return_value=[
            (Path("file1.heic"), Path("file1.png")),
            (Path("file2.heic"), Path("file2.png")),
        ])

        caplog.set_level(logging.INFO)
        result = run([Path(".")], output_format=["png"])

        assert result == 0
        assert "Found 2 HEIC files to convert" in caplog.messages
        assert "Conversion complete in 1.50 seconds" in caplog.messages
        assert "Success: 2" in caplog.messages

    def test_run_with_failures(self, mocker, caplog):
        """Test run with some conversion failures."""
        mock_converter = mocker.MagicMock()
        mock_converter.backends = [mocker.MagicMock()]

        mock_error = mocker.MagicMock()
        mock_error.source_file = Path("file.heic")
        mock_error.error_message = "Conversion failed"

        mock_results = mocker.MagicMock()
        mock_results.success_count = 0
        mock_results.failure_count = 1
        mock_results.total_time = 0.5
        mock_results.get_errors.return_value = [mock_error]
        mock_converter.convert_batch.return_value = mock_results

        mocker.patch("core.HeicConverter", return_value=mock_converter)
        mocker.patch("core.find_heic_files", return_value=[(Path("file.heic"), [Path("file.png")])])

        caplog.set_level(logging.ERROR)
        result = run([Path(".")], output_format=["png"])

        assert result == 1
        assert "Failed files:" in caplog.messages
        assert "  - file.heic: Conversion failed" in caplog.messages

    def test_run_keyboard_interrupt(self, mocker, caplog):
        """Test handling of keyboard interrupt."""
        mock_converter = mocker.patch("core.HeicConverter")
        mock_converter.side_effect = KeyboardInterrupt()

        caplog.set_level(logging.ERROR)
        result = run([Path(".")], output_format=["png"])

        assert result == 130
        assert "Conversion cancelled by user" in caplog.messages

    def test_run_unexpected_exception(self, mocker, caplog):
        """Test handling of unexpected exceptions."""
        mock_converter = mocker.patch("core.HeicConverter")
        mock_converter.side_effect = Exception("Unexpected error")

        caplog.set_level(logging.ERROR)
        result = run([Path(".")], output_format=["png"], verbose=False)

        assert result == 1
        assert "Unexpected error: Unexpected error (use --verbose for stack trace)" in caplog.messages

    def test_run_unexpected_exception_verbose(self, mocker, caplog):
        """Test handling of unexpected exceptions with verbose mode."""
        mock_converter = mocker.patch("core.HeicConverter")
        mock_converter.side_effect = Exception("Unexpected error")

        caplog.set_level(logging.ERROR)
        result = run([Path(".")], output_format=["png"], verbose=True)

        assert result == 1
        assert "Unexpected error" in caplog.messages

    def test_run_with_all_options(self, mocker):
        """Test run with all options specified."""
        mock_converter = mocker.MagicMock()
        mock_converter.backends = [mocker.MagicMock()]

        converter_kwargs = {}
        def mock_converter_cls(**kwargs):
            converter_kwargs.update(kwargs)
            return mock_converter

        find_kwargs = {}
        def mock_find(**kwargs):
            find_kwargs.update(kwargs)
            return []

        mocker.patch("core.HeicConverter", side_effect=mock_converter_cls)
        mocker.patch("core.find_heic_files", side_effect=mock_find)

        run(
            paths=[Path(".")],
            output_format=["jpg"],
            output_dir=Path("output"),
            quality=85,
            recursive=True,
            parallel=8,
            resize=1920,
            process_existing=False,
            strip_metadata=True,
            verbose=True,
        )

        assert converter_kwargs == {
            "output_format": ["jpg"],
            "quality": 85,
            "strip_metadata": True,
            "resize": 1920,
            "parallel_workers": 8,
        }

        assert find_kwargs == {
            "paths": [Path(".")],
            "output_format": ["jpg"],
            "output_dir": Path("output"),
            "recursive": True,
            "process_existing": False,
        }

class TestHeicConverter:
    """Test HeicConverter class."""

    def test_initialization_defaults(self, mocker):
        """Test converter initialization with defaults."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["png"])

        assert converter.output_format == ["png"]
        assert converter.quality == 90
        assert converter.strip_metadata is False
        assert converter.resize is None
        assert converter.parallel_workers == 4

    def test_initialization_custom(self, mocker):
        """Test converter initialization with custom values."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(
            output_format=["jpg", "png"],
            quality=85,
            strip_metadata=True,
            resize=1920,
            parallel_workers=8
        )

        assert converter.output_format == ["jpg", "png"]
        assert converter.quality == 85
        assert converter.strip_metadata is True
        assert converter.resize == 1920
        assert converter.parallel_workers == 8

    def test_initialize_backends_sips_available(self, mocker):
        """Test backend initialization when sips is available."""
        mock_sips = mocker.MagicMock()
        mock_sips.check_availability.return_value = True
        mock_sips.name = "sips"

        mock_pillow = mocker.MagicMock()
        mock_pillow.check_availability.return_value = False

        mocker.patch("core.SipsBackend", return_value=mock_sips)
        mocker.patch("core.PillowHeifBackend", return_value=mock_pillow)

        converter = HeicConverter(output_format=["png"])

        assert len(converter.backends) == 1
        assert converter.backends[0] == mock_sips

    def test_initialize_backends_pillow_available(self, mocker):
        """Test backend initialization when only pillow-heif is available."""
        mock_sips = mocker.MagicMock()
        mock_sips.check_availability.return_value = False

        mock_pillow = mocker.MagicMock()
        mock_pillow.check_availability.return_value = True
        mock_pillow.name = "pillow-heif"

        mocker.patch("core.SipsBackend", return_value=mock_sips)
        mocker.patch("core.PillowHeifBackend", return_value=mock_pillow)

        converter = HeicConverter(output_format=["png"])

        assert len(converter.backends) == 1
        assert converter.backends[0] == mock_pillow

    def test_initialize_backends_both_available(self, mocker):
        """Test backend initialization when both are available."""
        mock_sips = mocker.MagicMock()
        mock_sips.check_availability.return_value = True
        mock_sips.name = "sips"

        mock_pillow = mocker.MagicMock()
        mock_pillow.check_availability.return_value = True
        mock_pillow.name = "pillow-heif"

        mocker.patch("core.SipsBackend", return_value=mock_sips)
        mocker.patch("core.PillowHeifBackend", return_value=mock_pillow)

        converter = HeicConverter(output_format=["png"])

        assert len(converter.backends) == 2
        assert converter.backends[0] == mock_sips
        assert converter.backends[1] == mock_pillow

    def test_initialize_backends_strip_metadata_excludes_sips(self, mocker):
        """Test that sips backend is excluded when strip_metadata is True."""
        mock_sips = mocker.MagicMock()
        mock_sips.check_availability.return_value = True
        mock_sips.name = "sips"

        mock_pillow = mocker.MagicMock()
        mock_pillow.check_availability.return_value = True
        mock_pillow.name = "pillow-heif"

        mocker.patch("core.SipsBackend", return_value=mock_sips)
        mocker.patch("core.PillowHeifBackend", return_value=mock_pillow)

        converter = HeicConverter(output_format=["png"], strip_metadata=True)

        assert len(converter.backends) == 1
        assert converter.backends[0] == mock_pillow
        mock_sips.check_availability.assert_not_called()

    def test_get_backend_matching_format(self, mocker):
        """Test getting backend that supports the output format."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["png"])

        mock_backend1 = mocker.MagicMock()
        mock_backend1.supported_formats = {"jpeg", "jpg"}

        mock_backend2 = mocker.MagicMock()
        mock_backend2.supported_formats = {"png", "webp"}

        converter.backends = [mock_backend1, mock_backend2]

        backend = converter._get_backend("png")
        assert backend == mock_backend2

    def test_get_backend_no_match(self, mocker):
        """Test getting backend when none support the format."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["tiff"])

        mock_backend = mocker.MagicMock()
        mock_backend.supported_formats = {"png", "jpeg"}
        converter.backends = [mock_backend]

        backend = converter._get_backend("tiff")
        assert backend is None

    def test_convert_file_success(self, mocker):
        """Test successful file conversion."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["png"])

        mock_backend = mocker.MagicMock()
        mock_backend.supported_formats = {"png"}
        mock_backend.convert.return_value = ConversionResult(
            source_file=Path("test.heic"),
            output_file=Path("test.png"),
            success=True
        )
        converter.backends = [mock_backend]

        results = converter.convert_file(Path("test.heic"), [Path("output/test.png")])

        assert len(results) == 1
        assert results[0].success is True
        mock_backend.convert.assert_called_once()

    def test_convert_file_no_backend(self, mocker):
        """Test file conversion when no backend available."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["unknown"])
        converter.backends = []

        results = converter.convert_file(Path("test.heic"), [Path("test.unknown")])

        assert len(results) == 1
        assert results[0].success is False
        assert results[0].error_message is not None
        assert "No backend available" in results[0].error_message

    def test_convert_batch_sequential(self, mocker):
        """Test batch conversion in sequential mode."""
        progress_count = 0
        def mock_progress(*_args, **_kwargs):
            nonlocal progress_count
            progress_count += 1

        mocker.patch("core.log_progress", side_effect=mock_progress)
        mocker.patch.object(HeicConverter, "_initialize_backends")

        converter = HeicConverter(output_format=["png"], parallel_workers=1)

        # Mock convert_file to return success
        convert_count = 0
        def mock_convert_file(_source, _targets):
            nonlocal convert_count
            result = [ConversionResult(
                Path(f"file{convert_count}.heic"),
                success=True),
            ]
            convert_count += 1
            return result

        mocker.patch.object(converter, "convert_file", side_effect=mock_convert_file)

        file_pairs = [
            (Path(f"file{i}.heic"), [Path(f"file{i}.png")])
            for i in range(3)
        ]

        results = converter.convert_batch(file_pairs, parallel=False)

        assert results.success_count == 3
        assert results.failure_count == 0
        assert convert_count == 3
        assert progress_count == 3

    def test_convert_batch_parallel(self, mocker):
        """Test batch conversion in parallel mode."""
        progress_count = 0
        def mock_progress(*_args, **_kwargs):
            nonlocal progress_count
            progress_count += 1

        mocker.patch("core.log_progress", side_effect=mock_progress)
        mocker.patch.object(HeicConverter, "_initialize_backends")

        converter = HeicConverter(output_format=["png"], parallel_workers=4)

        # Mock the executor
        mock_executor = mocker.MagicMock()
        mock_future = mocker.MagicMock()
        mock_future.result.return_value = [ConversionResult(
            Path("test.heic"), success=True
        )]
        mock_executor.__enter__ = mocker.MagicMock(return_value=mock_executor)
        mock_executor.__exit__ = mocker.MagicMock(return_value=None)
        mock_executor.submit.return_value = mock_future

        executor_kwargs = {}
        def mock_executor_cls(**kwargs):
            executor_kwargs.update(kwargs)
            return mock_executor

        mocker.patch("core.concurrent.futures.ThreadPoolExecutor", side_effect=mock_executor_cls)

        # Mock as_completed
        def mock_as_completed(_futures):
            return [mock_future, mock_future]

        mocker.patch("core.concurrent.futures.as_completed", side_effect=mock_as_completed)

        file_pairs = [
            (Path("file1.heic"), [Path("file1.png")]),
            (Path("file2.heic"), [Path("file2.png")])
        ]

        results = converter.convert_batch(file_pairs, parallel=True)

        assert results.success_count == 2
        assert executor_kwargs["max_workers"] == 4

    def test_convert_batch_empty(self, mocker):
        """Test batch conversion with no files."""
        mocker.patch.object(HeicConverter, "_initialize_backends")
        converter = HeicConverter(output_format=["png"])

        results = converter.convert_batch([])

        assert results.success_count == 0
        assert results.failure_count == 0

    def test_convert_batch_with_failures(self, mocker):
        """Test batch conversion with mixed results."""
        progress_count = 0
        def mock_progress(*_args, **_kwargs):
            nonlocal progress_count
            progress_count += 1

        mocker.patch("core.log_progress", side_effect=mock_progress)
        mocker.patch.object(HeicConverter, "_initialize_backends")

        converter = HeicConverter(output_format=["png"])

        convert_results = [
            [ConversionResult(Path("file1.heic"), success=True)],
            [ConversionResult(Path("file2.heic"), success=False, error_message="Failed")],
            [ConversionResult(Path("file3.heic"), success=True)],
        ]
        convert_iter = iter(convert_results)

        def mock_convert_file(_source, _targets):
            return next(convert_iter)

        mocker.patch.object(converter, "convert_file", side_effect=mock_convert_file)

        file_pairs = [
            (Path(f"file{i}.heic"), [Path(f"file{i}.png")])
            for i in range(1, 4)
        ]

        results = converter.convert_batch(file_pairs, parallel=False)

        assert results.success_count == 2
        assert results.failure_count == 1
        errors = results.get_errors()
        assert len(errors) == 1
        assert errors[0].error_message == "Failed"
