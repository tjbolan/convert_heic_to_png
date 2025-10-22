#!/usr/bin/env python3
"""Data models for HEIC conversion operations."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ConversionResult:
    """Result of a single image conversion."""
    source_file: Path
    output_file: Path | None = None
    success: bool = False
    error_message: str | None = None
    processing_time: float = 0.0 # not used in BatchResults.total_time; for debugging if needed
    strip_metadata: bool = False


@dataclass
class BatchResults:
    """Results of batch conversion operation."""
    results: list[ConversionResult] = field(default_factory=list)
    success_count: int = 0
    failure_count: int = 0
    total_time: float = 0.0

    def add_result(self, result: ConversionResult) -> None:
        """Add a conversion result to batch."""
        self.results.append(result)
        if result.success:
            self.success_count += 1
        else:
            self.failure_count += 1

    def get_errors(self) -> list[ConversionResult]:
        """Get all failed conversions."""
        return [r for r in self.results if not r.success]

