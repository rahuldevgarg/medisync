"""Unit tests for MediSync data models."""

import pytest
from datetime import datetime
import json

from src.models import HealthMetric, MetricType, PatientProfile, Alert, AlertSeverity


class TestHealthMetric:
    """Test HealthMetric model."""
    
    def test_health_metric_creation(self):
        """Test creating a HealthMetric."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime(2025, 10, 9, 12, 0, 0),
            metric_type=MetricType.GLUCOSE,
            value=95.5,
            unit="mg/dL",
            device_id="DEVICE001",
            confidence=0.98,
            metadata={"source": "test"}
        )
        
        assert metric.patient_id == "TEST001"
        assert metric.metric_type == MetricType.GLUCOSE
        assert metric.value == 95.5
        assert metric.unit == "mg/dL"
        assert metric.confidence == 0.98
        
    def test_health_metric_to_dict(self):
        """Test converting HealthMetric to dictionary."""
        timestamp = datetime(2025, 10, 9, 12, 0, 0)
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=timestamp,
            metric_type=MetricType.HEART_RATE,
            value=72.0,
            unit="bpm",
            metadata={"test": "value"}
        )
        
        result = metric.to_dict()
        
        assert result["patient_id"] == "TEST001"
        assert result["timestamp"] == timestamp.isoformat()
        assert result["metric_type"] == "heart_rate"
        assert result["value"] == 72.0
        assert result["unit"] == "bpm"
        assert json.loads(result["metadata"]) == {"test": "value"}
        
    def test_health_metric_from_dict(self):
        """Test creating HealthMetric from dictionary."""
        data = {
            "patient_id": "TEST001",
            "timestamp": "2025-10-09T12:00:00",
            "metric_type": "glucose",
            "value": "95.5",
            "unit": "mg/dL",
            "device_id": "DEVICE001",
            "metadata": '{"source": "api"}'
        }
        
        metric = HealthMetric.from_dict(data)
        
        assert metric.patient_id == "TEST001"
        assert metric.metric_type == MetricType.GLUCOSE
        assert metric.value == 95.5
        assert metric.metadata == {"source": "api"}
        
    @pytest.mark.parametrize("metric_type,value,expected", [
        (MetricType.GLUCOSE, 65, True),  # Low glucose
        (MetricType.GLUCOSE, 300, True),  # High glucose
        (MetricType.GLUCOSE, 100, False),  # Normal glucose
        (MetricType.HEART_RATE, 35, True),  # Low HR
        (MetricType.HEART_RATE, 160, True),  # High HR
        (MetricType.HEART_RATE, 75, False),  # Normal HR
        (MetricType.OXYGEN_SATURATION, 85, True),  # Low O2
        (MetricType.OXYGEN_SATURATION, 95, False),  # Normal O2
    ])
    def test_is_critical(self, metric_type, value, expected):
        """Test critical value detection."""
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=metric_type,
            value=value,
            unit="unit"
        )
        
        assert metric.is_critical() == expected


class TestPatientProfile:
    """Test PatientProfile model."""
    
    def test_patient_profile_creation(self):
        """Test creating a PatientProfile."""
        profile = PatientProfile(
            patient_id="TEST001",
            age=45,
            gender="male",
            conditions=["diabetes", "hypertension"],
            risk_scores={"cardiovascular": 0.75, "diabetes": 0.9}
        )
        
        assert profile.patient_id == "TEST001"
        assert profile.age == 45
        assert profile.gender == "male"
        assert "diabetes" in profile.conditions
        assert profile.risk_scores["cardiovascular"] == 0.75
        
    def test_patient_profile_to_dict(self):
        """Test converting PatientProfile to dictionary."""
        profile = PatientProfile(
            patient_id="TEST001",
            age=45,
            gender="female",
            conditions=["diabetes"]
        )
        
        result = profile.to_dict()
        
        assert result["patient_id"] == "TEST001"
        assert result["age"] == 45
        assert result["gender"] == "female"
        assert result["conditions"] == ["diabetes"]
        assert isinstance(result["created_at"], str)
        assert isinstance(result["risk_scores"], str)  # JSON encoded


class TestAlert:
    """Test Alert model."""
    
    def test_alert_creation(self):
        """Test creating an Alert."""
        triggered_at = datetime.utcnow()
        alert = Alert(
            alert_id="ALERT001",
            patient_id="TEST001",
            alert_type="critical_glucose",
            severity=AlertSeverity.HIGH,
            message="Glucose level critical: 250 mg/dL",
            triggered_at=triggered_at,
            metadata={"value": 250}
        )
        
        assert alert.alert_id == "ALERT001"
        assert alert.patient_id == "TEST001"
        assert alert.severity == AlertSeverity.HIGH
        assert alert.resolved_at is None
        
    def test_alert_to_dict(self):
        """Test converting Alert to dictionary."""
        triggered_at = datetime(2025, 10, 9, 12, 0, 0)
        resolved_at = datetime(2025, 10, 9, 13, 0, 0)
        
        alert = Alert(
            alert_id="ALERT001",
            patient_id="TEST001",
            alert_type="test",
            severity=AlertSeverity.LOW,
            message="Test alert",
            triggered_at=triggered_at,
            resolved_at=resolved_at
        )
        
        result = alert.to_dict()
        
        assert result["alert_id"] == "ALERT001"
        assert result["severity"] == "low"
        assert result["triggered_at"] == triggered_at.isoformat()
        assert result["resolved_at"] == resolved_at.isoformat()