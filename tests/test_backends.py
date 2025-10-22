"""Tests for the backends module."""

import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from backends import ConversionBackend, PillowHeifBackend, SipsBackend


class TestConversionBackend:
    """Test ConversionBackend base class."""

    def test_initialization(self):
        """Test base backend initialization."""
        backend = ConversionBackend()

        assert backend.name == "base"
        assert backend.supported_formats == {"png", "jpeg", "jpg"}

    def test_check_availability_not_implemented(self):
        """Test that check_availability is not implemented in base class."""
        backend = ConversionBackend()

        with pytest.raises(NotImplementedError):
            backend.check_availability()

    def test_convert_not_implemented(self):
        """Test that convert is not implemented in base class."""
        backend = ConversionBackend()

        with pytest.raises(NotImplementedError):
            backend.convert(
                source=Path("test.heic"),
                target=Path("test.png"),
                fmt="png"
            )


class TestSipsBackend:
    """Test SipsBackend class."""

    def test_initialization(self):
        """Test sips backend initialization."""
        backend = SipsBackend()

        assert backend.name == "sips"
        assert backend.supported_formats == {"png", "jpeg", "jpg", "tiff", "bmp"}

    def test_check_availability_success(self, mocker):
        """Test sips availability check when available."""
        mocker.patch("backends.platform.system", return_value="Darwin")
        mocker.patch("backends.shutil.which", return_value="/usr/bin/sips")

        backend = SipsBackend()
        available = backend.check_availability()

        assert available is True
        assert backend.sips_path == "/usr/bin/sips"

    def test_check_availability_failure(self, mocker):
        """Test sips availability check when not available."""
        mocker.patch("backends.platform.system", return_value="Linux")

        backend = SipsBackend()
        available = backend.check_availability()

        assert available is False

    def test_check_availability_none(self, mocker):
        """Test sips availability check when which returns None."""
        mocker.patch("backends.platform.system", return_value="Darwin")
        mocker.patch("backends.shutil.which", return_value=None)

        backend = SipsBackend()
        available = backend.check_availability()

        assert available is False

    def test_convert_success(self, mocker):
        """Test successful conversion with sips."""
        backend = SipsBackend()
        source = Path("test.heic")
        target = Path("output/test.png")

        mock_run = mocker.patch("backends.subprocess.run")
        mock_run.return_value = mocker.MagicMock(returncode=0)

        result = backend.convert(source, target, "png")

        assert result.success is True
        assert result.source_file == source
        assert result.output_file == target
        assert result.processing_time > 0

        # Check that sips was called with correct basic arguments
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert str(source) in call_args
        assert str(target) in call_args

    def test_convert_with_jpeg_quality(self, mocker):
        """Test conversion with JPEG quality setting."""
        backend = SipsBackend()
        source = Path("test.heic")
        target = Path("test.jpg")

        mock_run = mocker.patch("backends.subprocess.run")
        mock_run.return_value = mocker.MagicMock(returncode=0)

        backend.convert(source, target, "jpg", quality=85)

        call_args = mock_run.call_args[0][0]
        assert "-s" in call_args
        assert "format" in call_args
        assert "jpg" in call_args
        assert "formatOptions" in call_args
        assert "85" in call_args

    def test_convert_with_resize(self, mocker):
        """Test conversion with resize option."""
        backend = SipsBackend()
        source = Path("test.heic")
        target = Path("test.png")

        mock_run = mocker.patch("backends.subprocess.run")
        mock_run.return_value = mocker.MagicMock(returncode=0)

        backend.convert(source, target, "png", resize=1920)

        call_args = mock_run.call_args[0][0]
        assert "--resampleWidth" in call_args
        assert "1920" in call_args

    def test_convert_failure(self, mocker):
        backend = SipsBackend()
        source = Path("test.heic")
        target = Path("test.png")

        mock_run = mocker.patch("backends.subprocess.run")
        mock_run.side_effect = subprocess.CalledProcessError(
            1, "sips", stderr="Conversion failed"
        )

        result = backend.convert(source, target, "png")

        assert result.success is False
        assert result.error_message is not None
        assert "sips conversion failed" in result.error_message
        assert result.output_file is None

    def test_convert_unexpected_error(self, mocker):
        """Test conversion with unexpected error."""
        backend = SipsBackend()
        source = Path("test.heic")
        target = Path("test.png")

        mock_run = mocker.patch("backends.subprocess.run")
        mock_run.side_effect = Exception("Unexpected")

        result = backend.convert(source, target, "png")

        assert result.success is False
        assert result.error_message is not None
        assert "Unexpected error" in result.error_message


class TestPillowHeifBackend:
    """Test PillowHeifBackend class."""

    def test_initialization(self):
        """Test pillow-heif backend initialization."""
        backend = PillowHeifBackend()

        assert backend.name == "pillow-heif"
        assert backend.supported_formats == {"png", "jpeg", "jpg", "webp", "bmp", "tiff"}
        assert backend._available is None

    def test_check_availability_not_installed(self, mocker):
        """Test availability when pillow-heif is not installed."""
        backend = PillowHeifBackend()
        original = sys.modules.pop("pillow_heif", None)  # restore at the end
        # Disable import finders so import raises ImportError/ModuleNotFoundError
        mocker.patch.object(sys, "meta_path", [], autospec=False)

        try:
            available = backend.check_availability()
        finally:
            # Restore any previous module to avoid side-effects across tests
            if original is not None:
                sys.modules["pillow_heif"] = original

        assert available is False
        assert backend._available is False

    def test_check_availability_installed(self, mocker):
        """Test availability when pillow-heif is installed."""
        backend = PillowHeifBackend()

        mock_pillow_heif = mocker.MagicMock()
        mocker.patch.dict(sys.modules, {"pillow_heif": mock_pillow_heif}, clear=False)

        available = backend.check_availability()

        assert available is True
        assert backend._available is True
        mock_pillow_heif.register_heif_opener.assert_called_once()

    def test_check_availability_cached(self, mocker):
        """Test that availability check is cached."""
        backend = PillowHeifBackend()
        backend._available = True

        # If the result is cached, we shouldn't need to touch pillow_heif at all.
        mock_pillow_heif = mocker.MagicMock()
        mocker.patch.dict(sys.modules, {"pillow_heif": mock_pillow_heif}, clear=False)

        available = backend.check_availability()

        assert available is True
        mock_pillow_heif.register_heif_opener.assert_not_called()  # import path not used

    def test_convert_success(self, mocker):
        """Test successful conversion with pillow-heif."""
        backend = PillowHeifBackend()
        source = Path("test.heic")
        target = Path("output/test.png")

        mock_image = mocker.MagicMock()
        mock_image.info = {}
        mock_image.size = (100, 100)
        mock_image.__enter__.return_value = mock_image
        mock_image.__exit__ = mocker.MagicMock(return_value=None)

        image_mod = mocker.MagicMock()
        image_mod.open.return_value = mock_image
        image_mod.Resampling = SimpleNamespace(LANCZOS="LANCZOS")
        imageops_mod = mocker.MagicMock()
        imageops_mod.exif_transpose = mocker.MagicMock(side_effect=lambda x: x)

        # Register fake modules for "from PIL import Image, ImageOps"
        mocker.patch.dict(
            sys.modules,
            {
                "PIL": ModuleType("PIL"),
                "PIL.Image": image_mod,
                "PIL.ImageOps": imageops_mod,
            },
            clear=False,
        )

        result = backend.convert(source, target, "png")

        assert result.success is True
        assert result.source_file == source
        assert result.output_file == target
        assert result.processing_time >= 0
        mock_image.save.assert_called_once()

    def test_convert_with_resize(self, mocker):
        """Test conversion with resize."""
        backend = PillowHeifBackend()
        source = Path("test.heic")
        target = Path("test.png")

        mock_image = mocker.MagicMock()
        mock_image.info = {}
        mock_image.size = (1000, 750)  # 4:3 aspect ratio
        mock_image.__enter__.return_value = mock_image
        mock_image.__exit__ = mocker.MagicMock(return_value=None)

        image_mod = mocker.MagicMock()
        image_mod.open.return_value = mock_image
        image_mod.Resampling = SimpleNamespace(LANCZOS="LANCZOS")

        imageops_mod = mocker.MagicMock()
        imageops_mod.exif_transpose = mocker.MagicMock(side_effect=lambda x: x)

        mocker.patch.dict(
            sys.modules,
            {
                "PIL": ModuleType("PIL"),
                "PIL.Image": image_mod,
                "PIL.ImageOps": imageops_mod,
            },
            clear=False,
        )

        backend.convert(source, target, "png", resize=800)

        # 1000 -> 800 width; expected height = round(750 * (800/1000)) = 600
        mock_image.resize.assert_called_once_with((800, 600), "LANCZOS")

    def test_convert_jpeg_with_quality(self, mocker):
        """Test JPEG conversion with quality."""
        backend = PillowHeifBackend()
        source = Path("test.heic")
        target = Path("test.jpg")

        mock_image = mocker.MagicMock()
        mock_image.info = {}
        mock_image.__enter__.return_value = mock_image
        mock_image.__exit__ = mocker.MagicMock(return_value=None)

        image_mod = mocker.MagicMock()
        image_mod.open.return_value = mock_image
        imageops_mod = mocker.MagicMock()
        imageops_mod.exif_transpose = mocker.MagicMock(side_effect=lambda x: x)

        image_mod.Resampling = SimpleNamespace(LANCZOS="LANCZOS")
        mocker.patch.dict(
            sys.modules,
            {
                "PIL": ModuleType("PIL"),
                "PIL.Image": image_mod,
                "PIL.ImageOps": imageops_mod,
            },
            clear=False,
        )

        backend.convert(source, target, "jpg", quality=85)

        call_args = mock_image.save.call_args
        assert call_args[0][0] == target
        assert call_args[0][1] == "JPEG"
        assert call_args[1]["quality"] == 85
        assert call_args[1]["optimize"] is True

    def test_convert_with_metadata_preservation(self, mocker):
        """Test metadata preservation."""
        backend = PillowHeifBackend()
        source = Path("test.heic")
        target = Path("test.png")

        mock_image = mocker.MagicMock()
        mock_image.info = {"exif": b"exif_data"}
        mock_image.__enter__.return_value = mock_image
        mock_image.__exit__ = mocker.MagicMock(return_value=None)

        image_mod = mocker.MagicMock()
        image_mod.open.return_value = mock_image
        image_mod.Resampling = SimpleNamespace(LANCZOS="LANCZOS")
        imageops_mod = mocker.MagicMock()
        imageops_mod.exif_transpose = mocker.MagicMock(side_effect=lambda x: x)

        mocker.patch.dict(
            sys.modules,
            {
                "PIL": ModuleType("PIL"),
                "PIL.Image": image_mod,
                "PIL.ImageOps": imageops_mod,
            },
            clear=False,
        )

        backend.convert(
            source, target, "png",
            strip_metadata=False  # keep metadata = default
        )

        call_args = mock_image.save.call_args
        assert "exif" in call_args[1]

    def test_convert_failure(self, mocker):
        """Test conversion failure."""
        backend = PillowHeifBackend()
        source = Path("test.heic")
        target = Path("test.png")

        image_mod = mocker.MagicMock()
        imageops_mod = mocker.MagicMock()

        image_mod.open.side_effect = RuntimeError("boom")

        mocker.patch.dict(
            sys.modules,
            {
                "PIL": ModuleType("PIL"),
                "PIL.Image": image_mod,
                "PIL.ImageOps": imageops_mod,
            },
            clear=False,
        )

        result = backend.convert(source, target, "png")

        assert result.success is False
        assert result.error_message is not None
        assert "boom" in result.error_message
        assert result.output_file is None
