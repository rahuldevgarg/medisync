"""Health data models for MediSync."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import json


class MetricType(str, Enum):
    """Types of health metrics."""
    GLUCOSE = "glucose"
    HEART_RATE = "heart_rate"
    BLOOD_PRESSURE_SYSTOLIC = "blood_pressure_systolic"
    BLOOD_PRESSURE_DIASTOLIC = "blood_pressure_diastolic"
    OXYGEN_SATURATION = "oxygen_saturation"
    TEMPERATURE = "temperature"
    WEIGHT = "weight"
    STEPS = "steps"
    SLEEP_DURATION = "sleep_duration"
    CALORIES_BURNED = "calories_burned"


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class HealthMetric:
    """Core health metric model."""
    
    patient_id: str
    timestamp: datetime
    metric_type: MetricType
    value: float
    unit: str
    device_id: Optional[str] = None
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Fivetran."""
        return {
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "metric_type": self.metric_type.value,
            "value": float(self.value),
            "unit": self.unit,
            "device_id": self.device_id,
            "confidence": self.confidence,
            "metadata": json.dumps(self.metadata) if self.metadata else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HealthMetric":
        """Create from dictionary."""
        metadata = data.get("metadata", {})
        if isinstance(metadata, str):
            metadata = json.loads(metadata) if metadata else {}
            
        return cls(
            patient_id=data["patient_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]) 
                      if isinstance(data["timestamp"], str) 
                      else data["timestamp"],
            metric_type=MetricType(data["metric_type"]),
            value=float(data["value"]),
            unit=data["unit"],
            device_id=data.get("device_id"),
            confidence=data.get("confidence"),
            metadata=metadata
        )
    
    def is_critical(self) -> bool:
        """Check if metric value is in critical range."""
        critical_ranges = {
            MetricType.GLUCOSE: (lambda x: x < 70 or x > 250),  # mg/dL
            MetricType.HEART_RATE: (lambda x: x < 40 or x > 150),  # bpm
            MetricType.BLOOD_PRESSURE_SYSTOLIC: (lambda x: x < 90 or x > 180),
            MetricType.BLOOD_PRESSURE_DIASTOLIC: (lambda x: x < 60 or x > 120),
            MetricType.OXYGEN_SATURATION: (lambda x: x < 90),  # percentage
            MetricType.TEMPERATURE: (lambda x: x < 95 or x > 103)  # Fahrenheit
        }
        
        checker = critical_ranges.get(self.metric_type)
        return checker(self.value) if checker else False


@dataclass
class PatientProfile:
    """Patient profile model."""
    
    patient_id: str
    age: Optional[int] = None
    gender: Optional[str] = None
    conditions: List[str] = field(default_factory=list)
    risk_scores: Dict[str, float] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for BigQuery."""
        return {
            "patient_id": self.patient_id,
            "age": self.age,
            "gender": self.gender,
            "conditions": self.conditions,
            "risk_scores": json.dumps(self.risk_scores),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class Alert:
    """Health alert model."""
    
    alert_id: str
    patient_id: str
    alert_type: str
    severity: AlertSeverity
    message: str
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for BigQuery."""
        return {
            "alert_id": self.alert_id,
            "patient_id": self.patient_id,
            "alert_type": self.alert_type,
            "severity": self.severity.value,
            "message": self.message,
            "triggered_at": self.triggered_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "metadata": json.dumps(self.metadata)
        }