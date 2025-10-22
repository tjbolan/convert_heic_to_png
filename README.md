# HEIC to PNG Converter

A robust, cross-platform Python tool for batch converting HEIC/HEIF images to PNG, JPEG, or WebP format with metadata preservation, parallel processing, and intelligent error handling.

## Features

- **Multiple Output Formats**: Convert to PNG, JPEG, or WebP - supports multiple formats in one run
- **Batch Processing**: Convert entire directories of images efficiently
- **Cross-Platform**: Works on macOS (native sips), Windows, and Linux (via pillow-heif)
- **Metadata Preservation**: Maintains EXIF data by default (optionally strip with --strip-metadata)
- **Parallel Processing**: Multi-threaded conversion for speed
- **Smart Error Handling**: Continues on individual failures with detailed reporting
- **Image Resizing**: Optional resizing while maintaining aspect ratio
- **Progress Tracking**: Real-time conversion progress with success/failure indicators
- **Skip Existing Files**: Intelligently skips already converted files by default
- **Flexible Output**: Automatic output directory naming with format suffix

## Requirements

- Python 3.12+ (dev pinned to 3.13; see `.python-version`)
- UV package manager (recommended)
- Optional: pillow-heif for cross-platform support

## Installation

### Using UV (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/convert_heic_to_png.git
cd convert_heic_to_png

# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install dependencies
uv venv
uv sync

# For cross-platform support, install pillow-heif
uv add pillow-heif pillow
```

### Using pip

```bash
# Clone the repository
git clone https://github.com/yourusername/convert_heic_to_png.git
cd convert_heic_to_png

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies for cross-platform support
pip install pillow-heif pillow
```

## Usage

### Basic Usage

Convert all HEIC files in the current directory and immediate subdirectories to PNG:

```bash
uv run python main.py
```

### Common Use Cases

#### Convert to JPEG with custom quality

```bash
uv run python main.py -f jpeg -q 85
```

#### Convert to multiple formats at once

```bash
uv run python main.py -f png jpeg webp
```

#### Process directories recursively with custom output prefix

```bash
uv run python main.py ~/Pictures -r -o converted
```

#### Convert with resizing for web

```bash
uv run python main.py -f webp --resize 1920 -q 80
```

#### Parallel processing for large batches

```bash
uv run python main.py ~/Photos -r -p 8 --process-existing
```

#### Strip metadata for privacy

```bash
uv run python main.py --strip-metadata -f jpeg
```

### Command-Line Options

```
positional arguments:
  paths                 Paths to files or directories to convert
                       (default: current directory)

options:
  -h, --help           Show help message and exit
  -f, --format FORMAT  Output format(s): png, jpeg, jpg, webp (default: png)
                       Can specify multiple formats: -f png jpeg webp
  -o, --output PREFIX  Output directory prefix for each format
                       Creates directories: <prefix>_<format>
                       (default: <input_dirname>_<format>, strips _heic/_heif suffix)
  -q, --quality 1-100  JPEG/WebP quality (default: 90)
  -r, --recursive      Process subdirectories recursively
  -p, --parallel N     Number of parallel workers (default: 4, use 1 for sequential)
  --resize WIDTH       Resize images to specified width in pixels (maintains aspect ratio)
  --process-existing   Process files even if they already exist in output
                       (default: skip existing files)
  --strip-metadata     Remove EXIF and other metadata (uses pillow-heif backend only)
  -v, --verbose        Enable verbose output
```

## Examples

### Photographer Workflow

Convert photos maintaining maximum quality and metadata:

```bash
uv run python main.py ~/Pictures/iPhone \
    --format jpeg \
    --quality 95 \
    --parallel 8
```

### Web Developer Workflow

Optimize images for web with resizing:

```bash
uv run python main.py ./photos \
    --format webp \
    --resize 1920 \
    --strip-metadata \
    --quality 85
```

### Archival Workflow

Lossless conversion with full metadata preservation:

```bash
uv run python main.py /Volumes/PhotoArchive \
    --format png \
    --recursive \
    --skip-existing
```

### Batch Processing Multiple Formats

Process large libraries to multiple formats at once:

```bash
uv run python main.py ~/Pictures \
    --recursive \
    --format png jpeg webp \
    --parallel 6 \
    --verbose
```

## Python API

The converter can also be used as a Python library:

```python
from pathlib import Path
from core import HeicConverter
from helpers import find_heic_files

# Initialize converter
converter = HeicConverter(
    output_format=['jpeg', 'png'],  # Multiple formats
    quality=85,
    strip_metadata=False,
    resize=1920,  # Optional resizing
    parallel_workers=4
)

# Convert single file
results = converter.convert_file(
    source=Path('photo.heic'),
    targets=[Path('output_jpg/photo.jpg'), Path('output_png/photo.png')]
)

# Batch conversion
files = find_heic_files(
    paths=[Path('/path/to/photos')],
    output_format=['jpeg', 'png'],
    recursive=True,
    process_existing=False  # Skip existing files
)

batch_results = converter.convert_batch(files, parallel=True)
print(f"Converted: {batch_results.success_count}")
print(f"Failed: {batch_results.failure_count}")
```

## Conversion Backends

The tool automatically selects the best available backend for each format:

**Current Application Support:**
- **PNG, JPEG**: Uses SIPS on macOS (fastest), falls back to Pillow-HEIF
- **WebP**: Uses Pillow-HEIF (cross-platform)

**Backend Capabilities:**
1. **SIPS (macOS)**: Native macOS tool, fastest performance
   - Used by app for: PNG, JPEG
   - Backend also supports: TIFF, BMP, GIF, PDF, ICNS, and more

2. **Pillow-HEIF**: Cross-platform Python library
   - Used by app for: PNG, JPEG, WebP
   - Backend also supports: BMP, TIFF, GIF, and other PIL/Pillow formats

Note: The application currently only implements PNG, JPEG, and WebP conversion. To support additional formats, the code would need to be extended to include them in the format validation and backend configuration.

## Performance

- **Speed**: 10-50 images/second depending on size and hardware
- **Memory**: Efficient streaming, typically <500MB even for large batches
- **Parallel**: Scales well with multiple CPU cores

## Troubleshooting

### No HEIC files found

- Check file extensions (.heic, .HEIC, .heif, .HEIF)
- Verify path permissions
- Use `-r` flag for recursive directory scanning

### Conversion failures

- Check available disk space
- Verify file permissions
- Try sequential processing with `-p 1` if parallel fails
- Output path overlap issue if there are two heic-file-continaing directories in the same directory with the same base name but the second has an extension "_heic" (eg, name/ and name_heic/)

### Missing dependencies

```bash
# Install pillow-heif for cross-platform support
uv add pillow-heif pillow

# Or with pip
pip install pillow-heif pillow
```

### Memory issues with large files

- Reduce parallel workers: `-p 2`
- Process in smaller batches
- Use `--skip-existing` to resume interrupted jobs

## Development

### Running Tests

```bash
# Run all tests
uv run pytest tests/ -v

# Run with coverage
uv run pytest tests/ --cov=main --cov-report=term-missing

# Run specific test file
uv run pytest tests/test_heic_to_png.py -v
```

### Code Quality

```bash
# Format code
uv run ruff format .

# Lint code
uv run ruff check .

# Type checking
uv run mypy main.py
```

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Uses [pillow-heif](https://github.com/bigcat88/pillow_heif) for cross-platform HEIF support
