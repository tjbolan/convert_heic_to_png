#!/usr/bin/env python3
"""Image conversion backends for HEIC processing."""

import logging
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

from models import ConversionResult

logger = logging.getLogger(__name__)


class ConversionBackend:
    """Base class for image conversion backends."""

    def __init__(self) -> None:
        """Initialize base backend."""
        self.name = "base"
        self.supported_formats = {"png", "jpeg", "jpg"}

    def check_availability(self) -> bool:
        """Check if this backend is available on the system."""
        raise NotImplementedError

    def convert(
        self,
        source: Path,
        target: Path,
        fmt: str,
        quality: int = 90,
        resize: int | None = None,
        strip_metadata: bool = False,
    ) -> ConversionResult:
        """Convert a single image."""
        raise NotImplementedError


class SipsBackend(ConversionBackend):
    """macOS sips-based conversion backend."""

    def __init__(self) -> None:
        """Initialize sips backend."""
        super().__init__()
        self.name = "sips"
        self.supported_formats = {"png", "jpeg", "jpg", "tiff", "bmp"}
        self.sips_path: str | None = None

    def check_availability(self) -> bool:
        """Check if sips is available (macOS only)."""
        if platform.system() != "Darwin":
            return False
        TRUSTED = os.pathsep.join(["/usr/bin", "/usr/local/bin"])
        path = shutil.which("sips", path=TRUSTED)
        if path:
            self.sips_path = path
            return True
        else:
            return False

    def convert(
        self,
        source: Path,
        target: Path,
        fmt: str,
        quality: int = 90,
        resize: int | None = None,
        strip_metadata: bool = False,
    ) -> ConversionResult:
        """Convert using sips command."""
        start_time = time.time()

        try:
            cmd = [self.sips_path, "-s", "format", fmt]

            # Add quality for JPEG
            if fmt == "jpg":
                cmd.extend(["-s", "formatOptions", str(quality)])

            if resize:
                cmd.extend(["--resampleWidth", str(resize)])

            cmd.extend([str(source), "--out", str(target)])

            subprocess.run(cmd, capture_output=True, text=True, check=True) # type: ignore[arg-type] # noqa: S603

            return ConversionResult(
                source_file=source,
                output_file=target,
                success=True,
                processing_time=time.time() - start_time,
                strip_metadata=strip_metadata,
            )

        except subprocess.CalledProcessError as e:
            return ConversionResult(
                source_file=source,
                success=False,
                error_message=f"sips conversion failed: {e.stderr}",
                processing_time=time.time() - start_time,
            )
        except Exception as e:
            return ConversionResult(
                source_file=source,
                success=False,
                error_message=f"Unexpected error: {e}",
                processing_time=time.time() - start_time,
            )


class PillowHeifBackend(ConversionBackend):
    """Cross-platform pillow-heif based backend."""

    def __init__(self) -> None:
        """Initialize pillow-heif backend."""
        super().__init__()
        self.name = "pillow-heif"
        self.supported_formats = {"png", "jpeg", "jpg", "webp", "bmp", "tiff"}
        self._available: bool | None = None

    def check_availability(self) -> bool:
        """Check if pillow-heif is installed."""
        if self._available is not None:
            return self._available

        try:
            import pillow_heif  # type: ignore[import-untyped]

            pillow_heif.register_heif_opener()
            self._available = True
            return True
        except ImportError:
            self._available = False
            return False

    def convert(
        self,
        source: Path,
        target: Path,
        fmt: str,
        quality: int = 90,
        resize: int | None = None,
        strip_metadata: bool = False,
    ) -> ConversionResult:
        """Convert using pillow-heif."""
        start_time = time.time()

        try:
            from PIL import Image, ImageOps

            # Prepare save options
            save_kwargs = {}

            if fmt == "jpg":
                save_kwargs["quality"] = quality
                save_kwargs["optimize"] = True
                fmt = "JPEG"
            elif fmt == "webp":
                save_kwargs["quality"] = quality
                save_kwargs["method"] = 6
                fmt = "WEBP"
            elif fmt == "png":
                save_kwargs["optimize"] = True
                fmt = "PNG"

            with Image.open(source) as img:
                try:
                    img = ImageOps.exif_transpose(img)
                except Exception as e:
                    logger.debug("exif_transpose failed: %s", e)

                if resize:
                    w, h = img.size
                    if w != resize:
                        target_h = max(1, round(h * (resize / float(w))))
                        img = img.resize((resize, target_h), Image.Resampling.LANCZOS)

                if not strip_metadata and hasattr(img, "info"):
                    exif = img.info.get("exif")
                    if exif:
                        save_kwargs["exif"] = exif

                img.save(target, fmt, **save_kwargs)

            return ConversionResult(
                source_file=source,
                output_file=target,
                success=True,
                processing_time=time.time() - start_time,
                strip_metadata=strip_metadata,
            )

        except Exception as e:
            return ConversionResult(
                source_file=source,
                success=False,
                error_message=f"Pillow-heif conversion failed: {e}",
                processing_time=time.time() - start_time,
            )
