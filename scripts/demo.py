#!/usr/bin/env python3
"""Demo script for MediSync connector."""

import asyncio
import sys
import os
from datetime import datetime, timedelta
import random
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import HealthMetric, MetricType
from src.validators import HealthDataValidator
from src.integrations import MockBigQueryClient
from src.config import config


def generate_demo_data(num_patients: int = 5, days: int = 7) -> list[HealthMetric]:
    """Generate realistic demo health data."""
    metrics = []
    
    # Patient profiles
    patients = [f"PATIENT_{i:03d}" for i in range(1, num_patients + 1)]
    
    # Metric configurations
    metric_configs = [
        {
            "type": MetricType.GLUCOSE,
            "unit": "mg/dL",
            "normal_range": (80, 120),
            "variability": 20,
            "readings_per_day": 4
        },
        {
            "type": MetricType.HEART_RATE,
            "unit": "bpm",
            "normal_range": (60, 90),
            "variability": 15,
            "readings_per_day": 24
        },
        {
            "type": MetricType.BLOOD_PRESSURE_SYSTOLIC,
            "unit": "mmHg",
            "normal_range": (110, 130),
            "variability": 10,
            "readings_per_day": 3
        },
        {
            "type": MetricType.OXYGEN_SATURATION,
            "unit": "%",
            "normal_range": (95, 100),
            "variability": 2,
            "readings_per_day": 12
        }
    ]
    
    # Generate data for each patient
    for patient_id in patients:
        # Patient-specific variations
        patient_factor = random.uniform(0.9, 1.1)
        
        for day in range(days):
            timestamp_base = datetime.now() - timedelta(days=days-day-1)
            
            for config in metric_configs:
                readings_per_day = config["readings_per_day"]
                
                for reading in range(readings_per_day):
                    # Calculate timestamp
                    hours_offset = (24 / readings_per_day) * reading
                    timestamp = timestamp_base + timedelta(hours=hours_offset)
                    
                    # Generate realistic value
                    base_value = random.uniform(*config["normal_range"])
                    value = base_value * patient_factor
                    
                    # Add time-based variations
                    if config["type"] == MetricType.GLUCOSE:
                        # Higher after meals
                        if hours_offset in [8, 13, 19]:
                            value *= 1.2
                    elif config["type"] == MetricType.HEART_RATE:
                        # Higher during day
                        if 8 <= hours_offset <= 20:
                            value *= 1.1
                    
                    # Add random variation
                    value += random.uniform(-config["variability"], config["variability"])
                    value = max(0, value)  # Ensure non-negative
                    
                    # Occasionally generate critical values
                    if random.random() < 0.05:  # 5% chance
                        if config["type"] == MetricType.GLUCOSE:
                            value = random.choice([65, 250])  # Low or high
                        elif config["type"] == MetricType.HEART_RATE:
                            value = random.choice([45, 140])
                    
                    metric = HealthMetric(
                        patient_id=patient_id,
                        timestamp=timestamp,
                        metric_type=config["type"],
                        value=round(value, 1),
                        unit=config["unit"],
                        device_id=f"DEMO_{config['type'].value.upper()}",
                        confidence=round(random.uniform(0.95, 0.99), 2),
                        metadata={
                            "source": "demo",
                            "generated": True
                        }
                    )
                    
                    metrics.append(metric)
    
    return sorted(metrics, key=lambda m: m.timestamp)


async def run_demo():
    """Run the MediSync demo."""
    print("\n🏥 MediSync Healthcare IoT Data Pipeline Demo")
    print("=" * 60)
    
    # Initialize components
    validator = HealthDataValidator()
    bigquery = MockBigQueryClient(
        project=config.google_cloud_project or "demo-project",
        dataset=config.google_cloud_dataset or "health_data"
    )
    
    # Set up BigQuery tables
    print("\n📊 Setting up data warehouse...")
    bigquery.create_dataset_if_not_exists()
    
    from src.connector_simple import schema
    for table_name, table_schema in schema({}).items():
        bigquery.create_table_if_not_exists(table_name, table_schema)
        print(f"   ✓ Created table: {table_name}")
    
    # Generate demo data
    print("\n🔄 Generating demo health data...")
    metrics = generate_demo_data(num_patients=5, days=7)
    print(f"   ✓ Generated {len(metrics)} health metrics")
    
    # Validate and process data
    print("\n✅ Validating health data...")
    valid_metrics = []
    critical_alerts = []
    
    for metric in metrics:
        if validator.validate_metric(metric):
            valid_metrics.append(metric)
            
            # Check for critical values
            if metric.is_critical():
                critical_alerts.append({
                    "patient_id": metric.patient_id,
                    "metric_type": metric.metric_type.value,
                    "value": metric.value,
                    "unit": metric.unit,
                    "timestamp": metric.timestamp.isoformat()
                })
    
    stats = validator.get_stats()
    print(f"   ✓ Validated {stats['validation_passed']} metrics")
    print(f"   ⚠️  Found {len(critical_alerts)} critical values")
    
    # Insert into BigQuery
    print("\n💾 Storing in BigQuery...")
    
    # Convert metrics to rows
    metric_rows = [m.to_dict() for m in valid_metrics]
    
    # Batch insert
    batch_size = 100
    for i in range(0, len(metric_rows), batch_size):
        batch = metric_rows[i:i + batch_size]
        bigquery.insert_rows("health_metrics", batch)
    
    print(f"   ✓ Inserted {len(metric_rows)} records")
    
    # Display sample data
    print("\n📈 Sample Health Metrics:")
    print("-" * 60)
    
    # Group by patient
    from collections import defaultdict
    by_patient = defaultdict(list)
    for metric in valid_metrics[-20:]:  # Last 20 metrics
        by_patient[metric.patient_id].append(metric)
    
    for patient_id, patient_metrics in sorted(by_patient.items())[:3]:
        print(f"\nPatient: {patient_id}")
        for metric in patient_metrics[:3]:
            critical = "⚠️ CRITICAL" if metric.is_critical() else ""
            print(f"  {metric.timestamp.strftime('%Y-%m-%d %H:%M')} | "
                  f"{metric.metric_type.value}: {metric.value} {metric.unit} {critical}")
    
    # Show critical alerts
    if critical_alerts:
        print("\n🚨 Critical Alerts:")
        print("-" * 60)
        for alert in critical_alerts[:5]:
            print(f"  Patient {alert['patient_id']}: "
                  f"{alert['metric_type']} = {alert['value']} {alert['unit']} "
                  f"at {alert['timestamp']}")
    
    # Show statistics
    print("\n📊 Statistics:")
    print("-" * 60)
    bq_stats = bigquery.get_stats()
    for table, count in bq_stats.items():
        print(f"  {table}: {count} records")
    
    print("\n✨ Demo completed successfully!")
    print("\nNext steps:")
    print("  1. Configure Terra API for real wearable data")
    print("  2. Set up MQTT broker for IoT devices")
    print("  3. Deploy to Google Cloud Platform")
    print("  4. Enable Vertex AI predictions")
    
    return True


if __name__ == "__main__":
    asyncio.run(run_demo())