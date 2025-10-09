#!/usr/bin/env python3
"""
MediSync Hello World Connector
Testing Fivetran SDK setup for healthcare IoT data pipeline
"""

from fivetran_connector_sdk import Connector
from fivetran_connector_sdk import Operations as op
from fivetran_connector_sdk import Logging as log

def schema(configuration: dict):
    """Define the schema for our healthcare data"""
    return {
        "health_metrics": {
            "patient_id": "STRING",
            "timestamp": "UTC_DATETIME", 
            "metric_type": "STRING",
            "value": "DECIMAL",
            "unit": "STRING",
            "device_id": "STRING"
        }
    }

def update(configuration: dict, state: dict):
    """Fetch and process healthcare data"""
    log.info("Starting MediSync data sync...")
    
    # Example: Simulated glucose reading
    yield op.upsert(
        "health_metrics",
        {
            "patient_id": "TEST001",
            "timestamp": "2025-10-09T12:00:00Z",
            "metric_type": "glucose",
            "value": 95.5,
            "unit": "mg/dL",
            "device_id": "GLUCOSE-001"
        }
    )
    
    # Example: Simulated heart rate
    yield op.upsert(
        "health_metrics", 
        {
            "patient_id": "TEST001",
            "timestamp": "2025-10-09T12:00:00Z",
            "metric_type": "heart_rate",
            "value": 72,
            "unit": "bpm",
            "device_id": "HR-MONITOR-001"
        }
    )
    
    log.info("MediSync sync completed!")
    return state

# Initialize the connector with SDK 2.2.1 syntax
@Connector
class MediSyncConnector:
    schema = schema
    update = update

# Run the connector (for local testing)
if __name__ == "__main__":
    # For SDK 2.2.1, use this test method
    import json
    config = {}
    state = {}
    
    print("Testing MediSync Connector...")
    print("Schema:", json.dumps(schema(config), indent=2))
    print("\nRunning update...")
    
    for operation in update(config, state):
        print("Operation:", operation)