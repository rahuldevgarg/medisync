"""Unit tests for MediSync validators."""

import pytest
from datetime import datetime

from src.models import HealthMetric, MetricType
from src.validators import HealthDataValidator, ValidationError


class TestHealthDataValidator:
    """Test HealthDataValidator."""
    
    @pytest.fixture
    def validator(self):
        """Create validator instance."""
        return HealthDataValidator(strict=False)
    
    @pytest.fixture
    def strict_validator(self):
        """Create strict validator instance."""
        return HealthDataValidator(strict=True)
    
    def test_validate_valid_metric(self, validator):
        """Test validating a valid metric."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mg/dL"
        )
        
        assert validator.validate_metric(metric) is True
        stats = validator.get_stats()
        assert stats["validation_passed"] == 1
        assert stats["validation_failed"] == 0
        
    def test_validate_missing_patient_id(self, validator):
        """Test validating metric with missing patient ID."""
        metric = HealthMetric(
            patient_id="",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mg/dL"
        )
        
        assert validator.validate_metric(metric) is False
        stats = validator.get_stats()
        assert stats["validation_failed"] == 1
        
    def test_validate_out_of_range(self, validator):
        """Test validating metric with out of range value."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=700.0,  # Too high
            unit="mg/dL"
        )
        
        assert validator.validate_metric(metric) is False
        
    def test_validate_wrong_units(self, validator):
        """Test validating metric with wrong units."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mmol/L"  # Wrong unit
        )
        
        # Should pass but with warning
        assert validator.validate_metric(metric) is True
        stats = validator.get_stats()
        assert stats["validation_warnings"] == 1
        
    @pytest.mark.parametrize("metric_type,value,expected", [
        (MetricType.GLUCOSE, 100, True),  # Normal
        (MetricType.GLUCOSE, -10, False),  # Negative
        (MetricType.GLUCOSE, 700, False),  # Too high
        (MetricType.HEART_RATE, 75, True),  # Normal
        (MetricType.HEART_RATE, 350, False),  # Too high
        (MetricType.OXYGEN_SATURATION, 95, True),  # Normal
        (MetricType.OXYGEN_SATURATION, 101, False),  # Too high
        (MetricType.STEPS, 10000, True),  # Normal
        (MetricType.STEPS, -5, False),  # Negative
    ])
    def test_validate_ranges(self, validator, metric_type, value, expected):
        """Test validation of different metric ranges."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=metric_type,
            value=value,
            unit=HealthDataValidator.EXPECTED_UNITS.get(metric_type, "unit")
        )
        
        assert validator.validate_metric(metric) == expected
        
    def test_strict_mode_raises_exception(self, strict_validator):
        """Test that strict mode raises exceptions."""
        metric = HealthMetric(
            patient_id="",  # Invalid
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mg/dL"
        )
        
        with pytest.raises(ValidationError):
            strict_validator.validate_metric(metric)
            
    def test_validate_batch(self, validator):
        """Test batch validation."""
        metrics = [
            HealthMetric(
                patient_id="TEST001",
                timestamp=datetime.utcnow(),
                metric_type=MetricType.GLUCOSE,
                value=100.0,
                unit="mg/dL"
            ),
            HealthMetric(
                patient_id="",  # Invalid
                timestamp=datetime.utcnow(),
                metric_type=MetricType.GLUCOSE,
                value=100.0,
                unit="mg/dL"
            ),
            HealthMetric(
                patient_id="TEST002",
                timestamp=datetime.utcnow(),
                metric_type=MetricType.HEART_RATE,
                value=75.0,
                unit="bpm"
            ),
        ]
        
        valid_metrics = validator.validate_batch(metrics)
        
        assert len(valid_metrics) == 2
        assert all(m.patient_id for m in valid_metrics)
        
    def test_stats_tracking(self, validator):
        """Test validation statistics tracking."""
        # Valid metric
        metric1 = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mg/dL"
        )
        validator.validate_metric(metric1)
        
        # Invalid metric
        metric2 = HealthMetric(
            patient_id="",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=100.0,
            unit="mg/dL"
        )
        validator.validate_metric(metric2)
        
        stats = validator.get_stats()
        assert stats["total_validated"] == 2
        assert stats["validation_passed"] == 1
        assert stats["validation_failed"] == 1
        
        # Reset stats
        validator.reset_stats()
        stats = validator.get_stats()
        assert stats["total_validated"] == 0