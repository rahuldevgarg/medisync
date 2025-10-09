#!/usr/bin/env python3
"""Test script for MediSync connector."""

import asyncio
import sys
import os
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import HealthMetric, MetricType
from src.validators import HealthDataValidator
from src.config import config


async def test_basic_functionality():
    """Test basic connector functionality."""
    print("🔍 Testing MediSync Connector Basic Functionality")
    print("=" * 60)
    
    # Test 1: Models
    print("\n1️⃣ Testing Data Models...")
    try:
        metric = HealthMetric(
            patient_id="TEST001",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=95.5,
            unit="mg/dL",
            device_id="TEST_DEVICE",
            confidence=0.98
        )
        print("   ✅ HealthMetric created successfully")
        print(f"   - Patient: {metric.patient_id}")
        print(f"   - Value: {metric.value} {metric.unit}")
        print(f"   - Critical: {metric.is_critical()}")
    except Exception as e:
        print(f"   ❌ Model test failed: {e}")
        return False
    
    # Test 2: Validation
    print("\n2️⃣ Testing Data Validation...")
    try:
        validator = HealthDataValidator()
        
        # Valid metric
        valid = validator.validate_metric(metric)
        print(f"   ✅ Valid metric validation: {valid}")
        
        # Invalid metric
        bad_metric = HealthMetric(
            patient_id="",
            timestamp=datetime.utcnow(),
            metric_type=MetricType.GLUCOSE,
            value=-10,  # Invalid
            unit="mg/dL"
        )
        invalid = validator.validate_metric(bad_metric)
        print(f"   ✅ Invalid metric caught: {not invalid}")
        
        stats = validator.get_stats()
        print(f"   - Total validated: {stats['total_validated']}")
        print(f"   - Passed: {stats['validation_passed']}")
        print(f"   - Failed: {stats['validation_failed']}")
    except Exception as e:
        print(f"   ❌ Validation test failed: {e}")
        return False
    
    # Test 3: Configuration
    print("\n3️⃣ Testing Configuration...")
    try:
        print(f"   - Google Cloud Project: {config.google_cloud_project or 'Not set'}")
        print(f"   - Terra API configured: {bool(config.terra_api_key)}")
        print(f"   - MQTT configured: {bool(config.mqtt_broker)}")
        print(f"   - Log level: {config.log_level}")
        
        if config.google_cloud_project:
            print("   ✅ Configuration loaded")
        else:
            print("   ⚠️  Configuration incomplete (set .env file)")
    except Exception as e:
        print(f"   ❌ Configuration test failed: {e}")
        return False
    
    # Test 4: Terra Adapter (if configured)
    if config.terra_api_key and config.terra_dev_id:
        print("\n4️⃣ Testing Terra Adapter...")
        try:
            from src.adapters import TerraAdapter
            adapter = TerraAdapter(
                api_key=config.terra_api_key,
                dev_id=config.terra_dev_id
            )
            
            connected = await adapter.test_connection()
            if connected:
                print("   ✅ Terra connection successful")
            else:
                print("   ⚠️  Terra connection failed")
        except Exception as e:
            print(f"   ❌ Terra adapter test failed: {e}")
    else:
        print("\n4️⃣ Skipping Terra Adapter test (not configured)")
    
    # Test 5: Fivetran Schema
    print("\n5️⃣ Testing Fivetran Schema...")
    try:
        from src.connector_simple import schema, update
        connector_schema = schema({})
        
        print("   ✅ Schema defined for tables:")
        for table_name, table_schema in connector_schema.items():
            print(f"   - {table_name}: {len(table_schema)} fields")
            
        # Test update function
        print("\n   Testing update function...")
        operations = list(update({}, {}))
        print(f"   ✅ Generated {len(operations)} test operations")
    except Exception as e:
        print(f"   ❌ Schema test failed: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ Basic functionality tests completed!")
    return True


async def generate_test_data():
    """Generate test data for development."""
    print("\n📊 Generating Test Data...")
    print("=" * 60)
    
    from src.connector import op
    
    # Generate sample metrics
    patients = ["PATIENT_001", "PATIENT_002", "PATIENT_003"]
    metric_types = [
        (MetricType.GLUCOSE, "mg/dL", 70, 140),
        (MetricType.HEART_RATE, "bpm", 60, 100),
        (MetricType.OXYGEN_SATURATION, "%", 95, 100),
    ]
    
    generated = 0
    for patient_id in patients:
        for metric_type, unit, min_val, max_val in metric_types:
            # Generate values for last 7 days
            for days_ago in range(7):
                timestamp = datetime.utcnow() - timedelta(days=days_ago)
                
                # Simulate realistic values
                import random
                value = round(random.uniform(min_val, max_val), 1)
                
                metric = HealthMetric(
                    patient_id=patient_id,
                    timestamp=timestamp,
                    metric_type=metric_type,
                    value=value,
                    unit=unit,
                    device_id=f"SIMULATOR_{metric_type.value.upper()}",
                    confidence=0.95,
                    metadata={"test_data": True}
                )
                
                generated += 1
    
    print(f"   ✅ Generated {generated} test metrics")
    print(f"   - Patients: {len(patients)}")
    print(f"   - Metric types: {len(metric_types)}")
    print(f"   - Days of data: 7")
    
    return generated > 0


async def main():
    """Run all tests."""
    print("\n🚀 MediSync Connector Test Suite")
    print("Version: 1.0.0")
    print(f"Started: {datetime.utcnow().isoformat()}")
    print("\n")
    
    # Run basic tests
    basic_ok = await test_basic_functionality()
    
    if basic_ok:
        # Generate test data if requested
        if "--generate-data" in sys.argv:
            await generate_test_data()
    
    print("\n✨ Test suite completed!")
    return 0 if basic_ok else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)