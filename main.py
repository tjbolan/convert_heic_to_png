#!/usr/bin/env python3
"""Convert HEIC images to PNG, JPEG, or WebP format."""

import argparse
import logging
from pathlib import Path

from core import run

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Convert HEIC images to PNG, JPEG, or WebP format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert HEIC files in current directory and immediate subdirectories (one-level deep) to PNG
  %(prog)s

  # Convert to JPEG with quality setting
  %(prog)s -f jpeg -q 85

  # Convert specific path(s) recursively with designated output path prefix
  %(prog)s ~/Pictures -r -o ~/converted

  # Convert with resizing and parallel processing
  %(prog)s -f webp --resize 1920,1080 -p 8
        """,
    )

    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        default=[Path.cwd()],
        help="Paths to files or directories to convert (default: current directory)",
    )

    parser.add_argument(
        "-f",
        "--format",
        type=str.lower,
        choices=["png", "jpeg", "jpg", "webp"],
        action="extend",
        nargs="+",
        help="One or more output formats (default: png)",
    )

    parser.add_argument(
        "-o", "--output", type=Path, metavar="<output_prefix>",
        help="Output directory prefix for each format in form <output_prefix>_<format> "
              "(default: <input_dirname>_<format>; strips _heic or _heif (case-insensitive) "
              "if at end of input path name(s))"
            )

    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=90,
        metavar="1-100",
        help="JPEG/WebP quality (default: 90)",
    )

    parser.add_argument(
        "-r", "--recursive", action="store_true", help="Process subdirectories recursively"
    )

    parser.add_argument(
        "-p",
        "--parallel",
        type=int,
        default=4,
        metavar="N",
        help="Number of parallel workers (default: 4, use 1 for sequential)",
    )

    parser.add_argument(
        "--resize", metavar="WIDTH",
        help="Resize images with new desired width pixels (maintains aspect ratio)"
    )

    parser.add_argument(
        "--process-existing", action="store_true",
        help="Process files even if they already exist in output (default: skip existing)"
    )

    parser.add_argument(
        "--strip-metadata", action="store_true", help="Remove EXIF and other metadata"
    )

    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Main script entry point."""
    args = parse_arguments(argv)

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # dedupe format(s); default to ["png"] if none provided
    formats = list(dict.fromkeys(
        ('jpg' if f == 'jpeg' else f)
        for f in (args.format or ['png'])
    ))

    if args.output is not None and args.output != Path(args.output.name):
        logger.error("--output must be a output directory prefix (no path separators)")
        return 1

    if not 1 <= args.quality <= 100:
        logger.error("Quality must be between 1 and 100")
        return 1

    resize = None
    if args.resize:
        try:
            resize = int(args.resize)
            if resize < 1:
                raise ValueError
        except ValueError:
            logger.error("Resize must be a positive integer")
            return 1

    return run(
        paths=args.paths,
        output_format=formats,
        output_dir=args.output,
        quality=args.quality,
        recursive=args.recursive,
        parallel=args.parallel,
        resize=resize,
        process_existing=args.process_existing,
        strip_metadata=args.strip_metadata,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    raise SystemExit(main())
