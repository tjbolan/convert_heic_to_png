#!/usr/bin/env python3
"""Utility functions for HEIC conversion operations."""

import logging
from itertools import chain
from pathlib import Path

from models import BatchResults, ConversionResult

logger = logging.getLogger(__name__)


def find_heic_files(
    paths: list[Path],
    output_format: list[str],
    output_dir: Path | None = None,
    recursive: bool = False,
    process_existing: bool = False,
        ) -> list[tuple[Path, list[Path]]]:
    """Find all HEIC files in given paths.

    Args:
        paths: List of path(s) to search
        output_format: Output image format(s)
        output_dir: Output directory prefix for converted files
        recursive: Search subdirectories recursively
        process_existing: Process files even if they already exist (default: False, skip existing)

    Returns:
        List of (source, [target_paths]) tuples
    """
    heic_files = []
    extensions = {".heic", ".heif"}
    ext_glob = "*.[Hh][Ee][Ii][CcFf]"

    for path in paths:
        if path.is_file() and path.suffix.lower() in extensions:
            # Single file
            targets = get_output_path(path, path.parent, output_dir, output_format)
            if process_existing:
                heic_files.append((path, targets))
            # only process targets that don't exist
            elif not all(t.exists() for t in targets):
                heic_files.append((path, [t for t in targets if not t.exists()]))
        elif path.is_dir():
            # Directory
            patterns = (f"**/{ext_glob}",) if recursive else (ext_glob, f"*/{ext_glob}")
            for file_path in chain.from_iterable(path.glob(p) for p in patterns):
                if not file_path.is_file():
                    continue
                targets = get_output_path(file_path, path, output_dir, output_format)
                if process_existing:
                    heic_files.append((file_path, targets))
                # only process targets that don't exist
                elif not all(t.exists() for t in targets):
                    heic_files.append((file_path, [t for t in targets if not t.exists()]))

    return heic_files


def get_output_path(
    source: Path,
    base_dir: Path,
    output_dir: Path | None,
    output_format: list[str],
        ) -> list[Path]:
    """Generate output paths for converted files.

    Args:
        source: Source file path
        base_dir: Base directory for relative path calculation
        output_dir: Optional output directory prefix
        output_format: Output image format(s)

    Returns:
        List of paths for the converted files (one per format)
    """
    output_paths = []

    # Normalize formats to start with dot
    formats = ["." + fmt for fmt in output_format]

    if output_dir == Path("."):
        output_dir = None

    if output_dir:
        # User specified output directory
        for fmt in formats:
            # Create format-specific output directory
            format_dir = Path(str(output_dir) + "_" + fmt[1:])

            # Preserve directory structure if processing directories
            rel_path = source.parent.relative_to(base_dir)
            target_dir = format_dir / rel_path

            target_dir.mkdir(parents=True, exist_ok=True)
            output_paths.append(target_dir / (source.stem + fmt))
    else:
        # No output directory specified - create format-specific directories next to source
        for fmt in formats:
            # if base_dir is "." then create generic name and strip _heic/_heif suffix if present
            base_name = base_dir.name
            if base_name == "":
                base_name = "converted"
            elif base_name.lower().endswith(("_heic", "_heif")):
                base_name = base_name[:-5]

            # Create format-specific directory
            format_dir = base_dir.parent / (base_name + "_" + fmt[1:])

            # Preserve directory structure if processing directories
            rel_path = source.parent.relative_to(base_dir)
            target_dir = format_dir / rel_path

            # if base_dir is "." but there is a relative path, add fmt to rel_path for target_dir
            if rel_path != Path(".") and base_dir.name == "":
                parts = list(rel_path.parts)
                first = parts[0]
                if first.lower().endswith(("_heic", "_heif")):
                    first = first[:-5]
                first = f"{first}_{fmt[1:]}"
                target_dir = Path(first).joinpath(*parts[1:]) if len(parts) > 1 else Path(first)

            target_dir.mkdir(parents=True, exist_ok=True)
            output_paths.append(target_dir / (source.stem + fmt))

    return output_paths


def log_progress(current: int, total: int, result: ConversionResult) -> None:
    """Print conversion progress.

    Args:
        current: Current file number
        total: Total number of files
        result: Conversion result for current file
    """
    status = "✓" if result.success else "✗"
    filename = result.source_file.name

    if result.success:
        logger.info("[%d/%d] %s %s", current, total, status, filename)
    else:
        logger.error("[%d/%d] %s %s: %s", current, total, status, filename, result.error_message)


def log_summary(batch_results: BatchResults) -> None:
    """Log summary information after batch conversion.

    Args:
        batch_results: batch results for conversion
    """
    logger.info("=" * 60)
    logger.info("Conversion complete in %.2f seconds", batch_results.total_time)
    logger.info("Success: %d", batch_results.success_count)
    logger.info("Failed: %d", batch_results.failure_count)
