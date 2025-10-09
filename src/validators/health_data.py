"""Health data validation utilities."""

from typing import Dict, Tuple, Optional
import structlog

from ..models import HealthMetric, MetricType


logger = structlog.get_logger(__name__)


class ValidationError(Exception):
    """Data validation error."""
    pass


class HealthDataValidator:
    """Validates health metric data."""
    
    # Valid ranges for each metric type
    VALID_RANGES: Dict[MetricType, Tuple[float, float]] = {
        MetricType.GLUCOSE: (0, 600),  # mg/dL
        MetricType.HEART_RATE: (20, 300),  # bpm
        MetricType.BLOOD_PRESSURE_SYSTOLIC: (50, 300),  # mmHg
        MetricType.BLOOD_PRESSURE_DIASTOLIC: (30, 200),  # mmHg
        MetricType.OXYGEN_SATURATION: (0, 100),  # percentage
        MetricType.TEMPERATURE: (90, 110),  # Fahrenheit
        MetricType.WEIGHT: (0, 1000),  # pounds
        MetricType.STEPS: (0, 100000),  # steps per day
        MetricType.SLEEP_DURATION: (0, 24),  # hours
        MetricType.CALORIES_BURNED: (0, 10000)  # calories
    }
    
    # Expected units for each metric type
    EXPECTED_UNITS: Dict[MetricType, str] = {
        MetricType.GLUCOSE: "mg/dL",
        MetricType.HEART_RATE: "bpm",
        MetricType.BLOOD_PRESSURE_SYSTOLIC: "mmHg",
        MetricType.BLOOD_PRESSURE_DIASTOLIC: "mmHg",
        MetricType.OXYGEN_SATURATION: "%",
        MetricType.TEMPERATURE: "F",
        MetricType.WEIGHT: "lbs",
        MetricType.STEPS: "steps",
        MetricType.SLEEP_DURATION: "hours",
        MetricType.CALORIES_BURNED: "calories"
    }
    
    def __init__(self, strict: bool = False):
        """Initialize validator.
        
        Args:
            strict: If True, raise exceptions. If False, log warnings.
        """
        self.strict = strict
        self._validation_stats = {
            "total_validated": 0,
            "validation_passed": 0,
            "validation_failed": 0,
            "validation_warnings": 0
        }
    
    def validate_metric(self, metric: HealthMetric) -> bool:
        """Validate a single health metric.
        
        Args:
            metric: HealthMetric to validate
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If strict mode and validation fails
        """
        self._validation_stats["total_validated"] += 1
        
        try:
            # Check patient ID
            if not metric.patient_id or not metric.patient_id.strip():
                raise ValidationError("Patient ID is required")
            
            # Check timestamp
            if not metric.timestamp:
                raise ValidationError("Timestamp is required")
            
            # Check metric type
            if not isinstance(metric.metric_type, MetricType):
                raise ValidationError(f"Invalid metric type: {metric.metric_type}")
            
            # Check value range
            if not self._validate_range(metric):
                raise ValidationError(
                    f"Value {metric.value} out of range for {metric.metric_type}"
                )
            
            # Check units
            if not self._validate_units(metric):
                self._handle_warning(f"Unexpected unit '{metric.unit}' for {metric.metric_type}")
            
            # Additional validations
            self._validate_metadata(metric)
            
            self._validation_stats["validation_passed"] += 1
            return True
            
        except ValidationError as e:
            self._validation_stats["validation_failed"] += 1
            logger.warning("validation_failed",
                metric_type=metric.metric_type.value,
                patient_id=metric.patient_id,
                value=metric.value,
                error=str(e)
            )
            
            if self.strict:
                raise
            return False
    
    def _validate_range(self, metric: HealthMetric) -> bool:
        """Validate metric value is within expected range."""
        valid_range = self.VALID_RANGES.get(metric.metric_type)
        
        if not valid_range:
            # Unknown metric type - allow it
            return True
            
        min_val, max_val = valid_range
        
        if metric.value < min_val or metric.value > max_val:
            logger.warning("value_out_of_range",
                metric_type=metric.metric_type.value,
                value=metric.value,
                expected_range=f"{min_val}-{max_val}"
            )
            return False
            
        return True
    
    def _validate_units(self, metric: HealthMetric) -> bool:
        """Validate metric units match expected."""
        expected_unit = self.EXPECTED_UNITS.get(metric.metric_type)
        
        if not expected_unit:
            # Unknown metric type
            return True
            
        return metric.unit == expected_unit
    
    def _validate_metadata(self, metric: HealthMetric) -> None:
        """Validate metric metadata."""
        if metric.metadata and not isinstance(metric.metadata, dict):
            raise ValidationError("Metadata must be a dictionary")
    
    def _handle_warning(self, message: str) -> None:
        """Handle validation warning."""
        self._validation_stats["validation_warnings"] += 1
        logger.warning("validation_warning", message=message)
    
    def get_stats(self) -> Dict[str, int]:
        """Get validation statistics."""
        return self._validation_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset validation statistics."""
        self._validation_stats = {
            "total_validated": 0,
            "validation_passed": 0,
            "validation_failed": 0,
            "validation_warnings": 0
        }
    
    @property
    def metric_ranges(self) -> Dict[MetricType, Tuple[float, float]]:
        """Get the valid ranges for metrics."""
        return self.VALID_RANGES.copy()
    
    def validate_batch(self, metrics: list[HealthMetric]) -> list[HealthMetric]:
        """Validate a batch of metrics.
        
        Args:
            metrics: List of HealthMetrics to validate
            
        Returns:
            List of valid HealthMetrics
        """
        valid_metrics = []
        
        for metric in metrics:
            if self.validate_metric(metric):
                valid_metrics.append(metric)
                
        logger.info("batch_validation_complete",
            total=len(metrics),
            valid=len(valid_metrics),
            invalid=len(metrics) - len(valid_metrics)
        )
        
        return valid_metrics