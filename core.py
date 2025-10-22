#!/usr/bin/env python3
"""Core business logic for HEIC to image conversion."""

import concurrent.futures
import logging
import time
from pathlib import Path

from backends import ConversionBackend, PillowHeifBackend, SipsBackend
from helpers import find_heic_files, log_progress, log_summary
from models import BatchResults, ConversionResult

logger = logging.getLogger(__name__)


def run(
    paths: list[Path],
    output_format: list[str],
    output_dir: Path | None = None,
    quality: int = 90,
    recursive: bool = False,
    parallel: int = 4,
    resize: int | None = None,
    process_existing: bool = False,
    strip_metadata: bool = False,
    verbose: bool = False,
) -> int:
    """Main conversion orchestration function.

    Args:
        paths: Paths to files or directories to convert
        output_format: Output image formats
        output_dir: Output directory prefix
        quality: JPEG/WebP quality
        recursive: Process subdirectories recursively
        parallel: Number of parallel workers
        resize: Resize dimensions
        process_existing: Process files even if they already exist (default: False)
        strip_metadata: Remove EXIF and other metadata
        verbose: Enable verbose output

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        converter = HeicConverter(
            output_format=output_format,
            quality=quality,
            strip_metadata=strip_metadata,
            resize=resize,
            parallel_workers=parallel,
        )

        if not converter.backends:
            logger.error("No conversion backend available")
            logger.error("Please install pillow-heif: uv add pillow-heif")
            return 1

        files_to_convert = find_heic_files(
            paths=paths,
            output_format=output_format,
            output_dir=output_dir,
            recursive=recursive,
            process_existing=process_existing,
        )

        if not files_to_convert:
            logger.info("No HEIC files found to convert")
            return 0

        logger.info("Found %d HEIC files to convert", len(files_to_convert))

        results = converter.convert_batch(file_pairs=files_to_convert, parallel=(parallel > 1))

        log_summary(results)

        if results.failure_count > 0:
            logger.error("Failed files:")
            for error in results.get_errors():
                logger.error("  - %s: %s", error.source_file, error.error_message)

        return 0 if results.failure_count == 0 else 1

    except KeyboardInterrupt:
        logger.error("Conversion cancelled by user")
        return 130
    except Exception as e:
        if verbose:
            logger.exception("Unexpected error")
        else:
            logger.error("Unexpected error: %s (use --verbose for stack trace)", e)
        return 1


class HeicConverter:
    """Main HEIC converter class orchestrating the conversion process."""

    def __init__(
        self,
        output_format: list[str],
        quality: int = 90,
        strip_metadata: bool = False,
        resize: int | None = None,
        parallel_workers: int = 4,
    ):
        """Initialize HEIC converter."""
        self.output_format = output_format
        self.quality = quality
        self.strip_metadata = strip_metadata
        self.resize = resize
        self.parallel_workers = parallel_workers

        self.backends: list[ConversionBackend] = []
        self._initialize_backends()

    def _initialize_backends(self) -> None:
        """Initialize and check available backends."""
        # Try sips first (fastest on macOS) - but not if strip_metadata is enabled
        # as sips doesn't have an easy way to strip all metadata
        if not self.strip_metadata:
            sips = SipsBackend()
            if sips.check_availability():
                self.backends.append(sips)
                logger.debug("Backend available: %s", sips.name)

        # Try pillow-heif (cross-platform)
        pillow = PillowHeifBackend()
        if pillow.check_availability():
            self.backends.append(pillow)
            logger.debug("Backend available: %s", pillow.name)

    def _get_backend(self, fmt: str) -> ConversionBackend | None:
        """Get the first available backend supporting the output format.

        Args:
            fmt: The specific format to check support for
        """
        for backend in self.backends:
            if fmt in backend.supported_formats:
                return backend
        return None

    def convert_file(self, source: Path, targets: list[Path]) -> list[ConversionResult]:
        """Convert a single HEIC file to multiple formats.

        Args:
            source: Source HEIC file path
            targets: List of target paths (one per format)

        Returns:
            List of ConversionResult objects (one per format)
        """
        results = []

        for target in targets:
            fmt = target.suffix[1:]

            backend = self._get_backend(fmt)
            if not backend:
                results.append(ConversionResult(
                    source_file=source,
                    success=False,
                    error_message=f"No backend available for format: {fmt}",
                ))
                continue

            result = backend.convert(
                source=source,
                target=target,
                fmt=fmt,
                quality=self.quality,
                resize=self.resize,
                strip_metadata=self.strip_metadata,
            )
            results.append(result)

        return results

    def convert_batch(
        self, file_pairs: list[tuple[Path, list[Path]]], parallel: bool = True
    ) -> BatchResults:
        """Convert multiple files in batch to multiple formats.

        Args:
            file_pairs: List of (source, [targets]) tuples
            parallel: Whether to use parallel processing

        Returns:
            BatchResults with all conversion results
        """
        results = BatchResults()
        total_conversions = sum(len(targets) for _, targets in file_pairs)
        start_time = time.time()

        logger.info(
            "Converting %d files to %d total outputs...", len(file_pairs), total_conversions
            )
        conversion_count = 0

        if parallel and self.parallel_workers > 1:
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=self.parallel_workers
            ) as executor:
                futures = []
                for source, targets in file_pairs:
                    future = executor.submit(self.convert_file, source, targets)
                    futures.append(future)

                for future in concurrent.futures.as_completed(futures):
                    file_results = future.result()
                    for result in file_results:
                        conversion_count += 1
                        results.add_result(result)
                        log_progress(conversion_count, total_conversions, result)
        else:
            # Sequential processing
            for source, targets in file_pairs:
                file_results = self.convert_file(source, targets)
                for result in file_results:
                    conversion_count += 1
                    results.add_result(result)
                    log_progress(conversion_count, total_conversions, result)

        results.total_time = time.time() - start_time
        return results
