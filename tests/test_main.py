"""Tests for the main module."""

import logging
from pathlib import Path

import pytest

from main import main, parse_arguments


class TestParseArguments:
    """Test command-line argument parsing."""

    def test_parse_arguments_defaults(self):
        """Test default argument values."""
        args = parse_arguments([])

        assert args.paths == [Path.cwd()]
        assert args.format is None  # defaults to None, converted to ['png'] later in main
        assert args.output is None
        assert args.quality == 90
        assert args.recursive is False
        assert args.parallel == 4
        assert args.resize is None
        assert args.process_existing is False
        assert args.strip_metadata is False
        assert args.verbose is False

    def test_parse_arguments_single_path(self):
        """Test parsing a single path argument."""
        args = parse_arguments(["~/Pictures"])

        assert args.paths == [Path("~/Pictures")]

    def test_parse_arguments_multiple_paths(self):
        """Test parsing multiple path arguments."""
        args = parse_arguments(["dir1", "dir2", "file.heic"])

        assert args.paths == [Path("dir1"), Path("dir2"), Path("file.heic")]

    def test_parse_arguments_format_options(self):
        """Test parsing format options."""
        args = parse_arguments(["-f", "png"])
        assert args.format == ["png"]

        args = parse_arguments(["--format", "jpeg"])
        assert args.format == ["jpeg"]

        args = parse_arguments(["-f", "jpg"])
        assert args.format == ["jpg"]

        args = parse_arguments(["-f", "webp"])
        assert args.format == ["webp"]

        args = parse_arguments(["-f", "png", "jpeg", "webp"])
        assert args.format == ["png", "jpeg", "webp"]

    def test_parse_arguments_quality(self):
        """Test parsing quality option."""
        args = parse_arguments(["-q", "85"])
        assert args.quality == 85

        args = parse_arguments(["--quality", "95"])
        assert args.quality == 95

    def test_parse_arguments_output_dir(self):
        """Test parsing output prefix option."""
        args = parse_arguments(["-o", "start"])
        assert args.output == Path("start")

        args = parse_arguments(["--output", "begin"])
        assert args.output == Path("begin")

    def test_parse_arguments_parallel(self):
        """Test parsing parallel workers option."""
        args = parse_arguments(["-p", "8"])
        assert args.parallel == 8

        args = parse_arguments(["--parallel", "1"])
        assert args.parallel == 1

    def test_parse_arguments_resize(self):
        """Test parsing resize option."""
        args = parse_arguments(["--resize", "1920"])
        assert args.resize == "1920"

        args = parse_arguments(["--resize", "800"])
        assert args.resize == "800"

    def test_parse_arguments_flags(self):
        """Test parsing boolean flag options."""
        args = parse_arguments([
            "-r",
            "--process-existing",
            "--strip-metadata",
            "-v"
        ])

        assert args.recursive is True
        assert args.process_existing is True
        assert args.strip_metadata is True
        assert args.verbose is True


    def test_parse_arguments_all_options(self):
        """Test parsing all options together."""
        args = parse_arguments([
            "~/Pictures",
            "/tmp/photos", # noqa: S108
            "-f", "jpeg",
            "-q", "85",
            "-o", "output",
            "--recursive",
            "-p", "8",
            "--resize", "1920",
            "--process-existing",
            "--strip-metadata",
            "-v"
        ])

        assert args.paths == [Path("~/Pictures"), Path("/tmp/photos")] # noqa: S108
        assert args.format == ["jpeg"]
        assert args.quality == 85
        assert args.output == Path("output")
        assert args.recursive is True
        assert args.parallel == 8
        assert args.resize == "1920"
        assert args.process_existing is True
        assert args.strip_metadata is True
        assert args.verbose is True

    def test_parse_arguments_help(self, capsys):
        """Test help output."""
        with pytest.raises(SystemExit) as exc_info:
            parse_arguments(["--help"])

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Convert HEIC images to PNG, JPEG, or WebP format" in captured.out
        assert "Examples:" in captured.out


class TestMainFunction:
    """Test the main function."""

    def test_main_success(self, mocker):
        """Test successful main execution."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 0

        result = main([])

        assert result == 0
        mock_run.assert_called_once()

    def test_main_with_arguments(self, mocker):
        """Test main with command-line arguments."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 0

        result = main([
            "~/Pictures",
            "-f", "jpeg",
            "-q", "85",
            "--recursive"
        ])

        assert result == 0
        mock_run.assert_called_once()
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["paths"] == [Path("~/Pictures")]
        assert call_kwargs["output_format"] == ["jpg"]  # Normalized in main
        assert call_kwargs["quality"] == 85
        assert call_kwargs["recursive"] is True

    def test_main_invalid_quality_low(self, caplog):
        """Test main with quality below valid range."""
        caplog.set_level(logging.ERROR)
        result = main(["-q", "0"])

        assert result == 1
        assert "Quality must be between 1 and 100" in caplog.messages

    def test_main_invalid_quality_high(self, caplog):
        """Test main with quality above valid range."""
        caplog.set_level(logging.ERROR)
        result = main(["-q", "101"])

        assert result == 1
        assert "Quality must be between 1 and 100" in caplog.messages

    def test_main_valid_resize(self, mocker):
        """Test main with valid resize parameter."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 0

        result = main(["--resize", "1920"])

        assert result == 0
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["resize"] == 1920

    def test_main_invalid_resize_non_numeric(self, caplog):
        """Test main with non-numeric resize values."""
        caplog.set_level(logging.ERROR)
        result = main(["--resize", "wide"])

        assert result == 1
        assert "Resize must be a positive integer" in caplog.messages

    def test_main_invalid_resize_negative(self, caplog):
        """Test main with negative resize values."""
        caplog.set_level(logging.ERROR)
        result = main(["--resize", "-100"])

        assert result == 1
        assert "Resize must be a positive integer" in caplog.messages

    def test_main_invalid_output_with_path_separator(self, caplog):
        """Test main with output containing path separators."""
        caplog.set_level(logging.ERROR)
        result = main(["-o", "/tmp/output"]) # noqa: S108

        assert result == 1
        assert "--output must be a output directory prefix (no path separators)" in caplog.messages

    def test_main_all_parameters(self, mocker):
        """Test main with all parameters."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 0

        result = main([
            "~/Pictures",
            "-f", "webp",
            "-o", "output",
            "-q", "75",
            "-r",
            "-p", "16",
            "--resize", "800",
            "--process-existing",
            "--strip-metadata",
            "-v"
        ])

        assert result == 0

        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["paths"] == [Path("~/Pictures")]
        assert call_kwargs["output_format"] == ["webp"]
        assert call_kwargs["output_dir"] == Path("output")
        assert call_kwargs["quality"] == 75
        assert call_kwargs["recursive"] is True
        assert call_kwargs["parallel"] == 16
        assert call_kwargs["resize"] == 800
        assert call_kwargs["process_existing"] is True
        assert call_kwargs["strip_metadata"] is True
        assert call_kwargs["verbose"] is True

    def test_main_failure(self, mocker):
        """Test main when conversion fails."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 1

        result = main([])

        assert result == 1

    def test_main_no_paths_uses_cwd(self, mocker):
        """Test that no paths defaults to current directory."""
        mock_run = mocker.patch("main.run")
        mock_run.return_value = 0

        main([])

        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["paths"] == [Path.cwd()]
