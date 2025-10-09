"""Simplified MediSync Fivetran connector for testing."""

import json
from datetime import datetime
from typing import Dict, Any

from fivetran_connector_sdk import Connector
from fivetran_connector_sdk import Operations as op

from .models import HealthMetric, MetricType


def schema(configuration: dict) -> dict:
    """Define the schema for MediSync health data."""
    return {
        "health_metrics": {
            "id": "STRING",
            "patient_id": "STRING", 
            "timestamp": "UTC_DATETIME",
            "metric_type": "STRING",
            "value": "DECIMAL",
            "unit": "STRING",
            "device_id": "STRING",
            "confidence": "DECIMAL",
            "metadata": "JSON"
        }
    }


def update(configuration: dict, state: dict):
    """Sync health data - simplified version for testing."""
    # For testing, generate some sample data
    test_metrics = [
        HealthMetric(
            patient_id="DEMO_001",
            timestamp=datetime.now(),
            metric_type=MetricType.GLUCOSE,
            value=105.0,
            unit="mg/dL",
            device_id="SIMULATOR",
            confidence=0.95,
            metadata={"source": "demo"}
        ),
        HealthMetric(
            patient_id="DEMO_001",
            timestamp=datetime.now(),
            metric_type=MetricType.HEART_RATE,
            value=72.0,
            unit="bpm",
            device_id="SIMULATOR",
            confidence=0.98,
            metadata={"source": "demo"}
        ),
        HealthMetric(
            patient_id="DEMO_002",
            timestamp=datetime.now(),
            metric_type=MetricType.OXYGEN_SATURATION,
            value=98.0,
            unit="%",
            device_id="SIMULATOR",
            confidence=0.99,
            metadata={"source": "demo"}
        )
    ]
    
    # Process each metric
    for metric in test_metrics:
        # Generate unique ID
        metric_id = f"{metric.patient_id}_{metric.timestamp.isoformat()}_{metric.metric_type.value}"
        
        # Convert to dict and add ID
        metric_dict = metric.to_dict()
        metric_dict["id"] = metric_id
        
        # Yield upsert operation
        yield op.upsert("health_metrics", metric_dict)
    
    # Return updated state
    new_state = state.copy()
    new_state["last_sync"] = datetime.now().isoformat()
    return new_state


# Create the Fivetran connector
@Connector
class MediSyncConnector:
    """MediSync Healthcare IoT Data Connector."""
    schema = schema
    update = update

# Export the connector instance
connector = MediSyncConnector