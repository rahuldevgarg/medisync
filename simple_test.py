#!/usr/bin/env python3
"""
Simple test to verify Fivetran SDK is working
"""

from fivetran_connector_sdk import Connector
from fivetran_connector_sdk import Operations as op

def schema(configuration: dict):
    """Define the schema for our healthcare data"""
    return {
        "health_metrics": {
            "patient_id": "STRING",
            "timestamp": "UTC_DATETIME", 
            "value": "DECIMAL"
        }
    }

def update(configuration: dict, state: dict):
    """Simple update function"""
    # Return a glucose reading
    yield op.upsert(
        "health_metrics",
        {
            "patient_id": "TEST001",
            "timestamp": "2025-10-09T12:00:00Z",
            "value": 95.5
        }
    )
    return state

# Test it
print("✅ Fivetran SDK working!")
print("Schema:", schema({}))
print("\nGenerating test data...")
for op in update({}, {}):
    print("Operation type:", type(op))
    print("Success! Ready to build MediSync connector!")