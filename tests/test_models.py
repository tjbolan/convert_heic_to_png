"""Tests for the models module."""

from pathlib import Path

from models import BatchResults, ConversionResult


class TestConversionResult:
    """Test ConversionResult dataclass."""

    def test_conversion_result_creation(self):
        """Test creating a ConversionResult."""
        result = ConversionResult(
            source_file=Path("test.heic"),
            output_file=Path("test.png"),
            success=True,
            processing_time=1.5,
            strip_metadata=True,
        )

        assert result.source_file == Path("test.heic")
        assert result.output_file == Path("test.png")
        assert result.success is True
        assert result.error_message is None
        assert result.processing_time == 1.5
        assert result.strip_metadata is True

    def test_conversion_result_with_error(self):
        """Test ConversionResult with error."""
        result = ConversionResult(
            source_file=Path("test.heic"),
            success=False,
            error_message="Conversion failed"
        )

        assert result.output_file is None
        assert result.success is False
        assert result.error_message == "Conversion failed"
        assert result.processing_time == 0.0
        assert result.strip_metadata is False

    def test_conversion_result_defaults(self):
        """Test ConversionResult default values."""
        result = ConversionResult(source_file=Path("test.heic"))

        assert result.source_file == Path("test.heic")
        assert result.output_file is None
        assert result.success is False
        assert result.error_message is None
        assert result.processing_time == 0.0
        assert result.strip_metadata is False


class TestBatchResults:
    """Test BatchResults dataclass."""

    def test_batch_results_initialization(self):
        """Test BatchResults initialization."""
        batch = BatchResults()

        assert batch.results == []
        assert batch.success_count == 0
        assert batch.failure_count == 0
        assert batch.total_time == 0.0

    def test_batch_results_add_success(self):
        """Test adding successful result to batch."""
        batch = BatchResults()
        result = ConversionResult(
            source_file=Path("test.heic"),
            output_file=Path("test.png"),
            success=True,
            processing_time=0.5
        )

        batch.add_result(result)

        assert batch.success_count == 1
        assert batch.failure_count == 0
        assert len(batch.results) == 1
        assert batch.results[0] == result

    def test_batch_results_add_failure(self):
        """Test adding failed result to batch."""
        batch = BatchResults()
        result = ConversionResult(
            source_file=Path("test.heic"),
            success=False,
            error_message="Failed"
        )

        batch.add_result(result)

        assert batch.success_count == 0
        assert batch.failure_count == 1
        assert len(batch.results) == 1
        assert batch.results[0] == result

    def test_batch_results_add_multiple(self):
        """Test adding multiple results."""
        batch = BatchResults()

        for i in range(5):
            result = ConversionResult(
                source_file=Path(f"test{i}.heic"),
                success=(i % 2 == 0)  # Alternate success/failure
            )
            batch.add_result(result)

        assert batch.success_count == 3  # 0, 2, 4
        assert batch.failure_count == 2  # 1, 3
        assert len(batch.results) == 5

    def test_batch_results_get_errors(self):
        """Test getting error results from batch."""
        batch = BatchResults()

        # Add mixed results
        batch.add_result(ConversionResult(Path("success.heic"), success=True))
        batch.add_result(ConversionResult(
            Path("fail1.heic"),
            success=False,
            error_message="Error 1"
        ))
        batch.add_result(ConversionResult(
            Path("fail2.heic"),
            success=False,
            error_message="Error 2"
        ))
        batch.add_result(ConversionResult(Path("success2.heic"), success=True))

        errors = batch.get_errors()

        assert len(errors) == 2
        assert all(not r.success for r in errors)
        assert errors[0].source_file == Path("fail1.heic")
        assert errors[1].source_file == Path("fail2.heic")
        assert errors[0].error_message == "Error 1"
        assert errors[1].error_message == "Error 2"

    def test_batch_results_get_errors_empty(self):
        """Test get_errors when no failures."""
        batch = BatchResults()
        batch.add_result(ConversionResult(Path("test.heic"), success=True))

        errors = batch.get_errors()

        assert errors == []

    def test_batch_results_total_time(self):
        """Test setting total_time."""
        batch = BatchResults()
        batch.total_time = 10.5

        assert batch.total_time == 10.5
