#!/usr/bin/env python3
"""Interactive testing script for MediSync connector."""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, timedelta
import random
from src.models import HealthMetric, MetricType
from src.validators import HealthDataValidator
from src.integrations import MockBigQueryClient

def print_menu():
    """Print interactive menu."""
    print("\n" + "="*60)
    print("🏥 MediSync Connector - Interactive Test")
    print("="*60)
    print("1. Generate and view sample data")
    print("2. Simulate real-time data stream")
    print("3. Test critical value detection")
    print("4. Validate custom metric")
    print("5. Show data statistics")
    print("6. Export data to CSV")
    print("7. Stream from public datasets (NEW!)")
    print("8. Exit")
    print("-"*60)

def generate_sample_data(num_records=10):
    """Generate sample health metrics."""
    metrics = []
    patient_ids = ["PATIENT_001", "PATIENT_002", "PATIENT_003"]
    
    for _ in range(num_records):
        metric_type = random.choice(list(MetricType))
        patient_id = random.choice(patient_ids)
        
        # Generate realistic values
        if metric_type == MetricType.GLUCOSE:
            value = random.uniform(70, 140)
            unit = "mg/dL"
        elif metric_type == MetricType.HEART_RATE:
            value = random.uniform(55, 100)
            unit = "bpm"
        elif metric_type == MetricType.BLOOD_PRESSURE_SYSTOLIC:
            value = random.uniform(100, 140)
            unit = "mmHg"
        elif metric_type == MetricType.OXYGEN_SATURATION:
            value = random.uniform(92, 100)
            unit = "%"
        elif metric_type == MetricType.TEMPERATURE:
            value = random.uniform(36, 38)
            unit = "°C"
        else:
            value = random.uniform(0, 10000)
            unit = "units"
        
        metric = HealthMetric(
            patient_id=patient_id,
            timestamp=datetime.now() - timedelta(minutes=random.randint(0, 60)),
            metric_type=metric_type,
            value=round(value, 1),
            unit=unit,
            device_id=f"DEVICE_{random.randint(1, 5):03d}",
            confidence=round(random.uniform(0.95, 0.99), 2)
        )
        metrics.append(metric)
    
    return sorted(metrics, key=lambda m: m.timestamp)

async def simulate_realtime():
    """Simulate real-time data stream."""
    print("\n🔄 Simulating real-time data stream (press Ctrl+C to stop)...")
    
    validator = HealthDataValidator()
    bigquery = MockBigQueryClient("demo-project", "health_data")
    
    try:
        while True:
            # Generate one metric
            metric = generate_sample_data(1)[0]
            
            # Validate
            if validator.validate_metric(metric):
                status = "✅ Valid"
                if metric.is_critical():
                    status += " ⚠️ CRITICAL"
            else:
                status = "❌ Invalid"
            
            # Display
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] New data received:")
            print(f"  Patient: {metric.patient_id}")
            print(f"  Type: {metric.metric_type.value}")
            print(f"  Value: {metric.value} {metric.unit}")
            print(f"  Device: {metric.device_id}")
            print(f"  Status: {status}")
            
            # Store in mock BigQuery
            bigquery.insert_rows("health_metrics", [metric.to_dict()])
            
            await asyncio.sleep(2)
            
    except KeyboardInterrupt:
        print("\n\n✋ Stream stopped")
        stats = bigquery.get_stats()
        print(f"📊 Total records stored: {stats.get('health_metrics', 0)}")

def test_critical_values():
    """Test critical value detection."""
    print("\n🚨 Testing Critical Value Detection")
    print("-"*60)
    
    critical_cases = [
        ("Hypoglycemia", MetricType.GLUCOSE, 50, "mg/dL"),
        ("Hyperglycemia", MetricType.GLUCOSE, 300, "mg/dL"),
        ("Bradycardia", MetricType.HEART_RATE, 40, "bpm"),
        ("Tachycardia", MetricType.HEART_RATE, 150, "bpm"),
        ("Hypoxemia", MetricType.OXYGEN_SATURATION, 88, "%"),
        ("Normal Glucose", MetricType.GLUCOSE, 95, "mg/dL"),
        ("Normal Heart Rate", MetricType.HEART_RATE, 75, "bpm"),
    ]
    
    for name, metric_type, value, unit in critical_cases:
        metric = HealthMetric(
            patient_id="TEST_PATIENT",
            timestamp=datetime.now(),
            metric_type=metric_type,
            value=value,
            unit=unit
        )
        
        is_critical = metric.is_critical()
        symbol = "🚨" if is_critical else "✅"
        print(f"{symbol} {name}: {value} {unit} - {'CRITICAL' if is_critical else 'Normal'}")

def validate_custom():
    """Validate a custom metric."""
    print("\n📝 Enter Custom Metric Details")
    print("-"*60)
    
    try:
        # Get metric type
        print("Available metric types:")
        for i, mt in enumerate(MetricType):
            print(f"  {i+1}. {mt.value}")
        
        choice = int(input("\nSelect metric type (1-7): "))
        metric_type = list(MetricType)[choice-1]
        
        # Get value
        value = float(input(f"Enter value for {metric_type.value}: "))
        
        # Create metric
        units_map = {
            MetricType.GLUCOSE: "mg/dL",
            MetricType.HEART_RATE: "bpm",
            MetricType.BLOOD_PRESSURE_SYSTOLIC: "mmHg",
            MetricType.OXYGEN_SATURATION: "%",
            MetricType.TEMPERATURE: "°C",
            MetricType.STEPS: "steps",
            MetricType.WEIGHT: "kg"
        }
        
        metric = HealthMetric(
            patient_id="CUSTOM_TEST",
            timestamp=datetime.now(),
            metric_type=metric_type,
            value=value,
            unit=units_map.get(metric_type, "units")
        )
        
        # Validate
        validator = HealthDataValidator()
        is_valid = validator.validate_metric(metric)
        is_critical = metric.is_critical() if is_valid else False
        
        print(f"\n📊 Validation Results:")
        print(f"  Valid: {'✅ Yes' if is_valid else '❌ No'}")
        print(f"  Critical: {'🚨 Yes' if is_critical else '✅ No'}")
        
        # Show expected ranges
        ranges = validator.metric_ranges.get(metric_type)
        if ranges:
            print(f"  Expected range: {ranges[0]}-{ranges[1]} {metric.unit}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def show_statistics():
    """Show data statistics."""
    print("\n📊 Generating Data Statistics")
    print("-"*60)
    
    # Generate larger dataset
    metrics = generate_sample_data(1000)
    validator = HealthDataValidator()
    
    # Validate all
    valid_count = sum(1 for m in metrics if validator.validate_metric(m))
    critical_count = sum(1 for m in metrics if m.is_critical())
    
    # Group by type
    by_type = {}
    for metric in metrics:
        if metric.metric_type not in by_type:
            by_type[metric.metric_type] = []
        by_type[metric.metric_type].append(metric.value)
    
    print(f"\nTotal metrics: {len(metrics)}")
    print(f"Valid metrics: {valid_count} ({valid_count/len(metrics)*100:.1f}%)")
    print(f"Critical values: {critical_count} ({critical_count/len(metrics)*100:.1f}%)")
    
    print("\nMetrics by type:")
    for metric_type, values in by_type.items():
        avg_value = sum(values) / len(values)
        min_value = min(values)
        max_value = max(values)
        print(f"  {metric_type.value}:")
        print(f"    Count: {len(values)}")
        print(f"    Avg: {avg_value:.1f}")
        print(f"    Min: {min_value:.1f}")
        print(f"    Max: {max_value:.1f}")

def export_to_csv():
    """Export sample data to CSV."""
    import csv
    
    print("\n💾 Exporting Data to CSV")
    print("-"*60)
    
    # Generate data
    num_records = int(input("Number of records to generate (default 100): ") or "100")
    metrics = generate_sample_data(num_records)
    
    # Export
    filename = f"medisync_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    with open(filename, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'patient_id', 'timestamp', 'metric_type', 'value', 
            'unit', 'device_id', 'confidence', 'metadata', 'is_critical'
        ])
        writer.writeheader()
        
        for metric in metrics:
            row = metric.to_dict()
            row['is_critical'] = metric.is_critical()
            # Convert metadata dict to string for CSV
            row['metadata'] = str(row.get('metadata', {}))
            writer.writerow(row)
    
    print(f"✅ Exported {len(metrics)} records to {filename}")

async def main():
    """Main interactive loop."""
    while True:
        print_menu()
        
        try:
            choice = input("\nSelect option (1-8): ")
            
            if choice == "1":
                metrics = generate_sample_data(10)
                print(f"\n📊 Generated {len(metrics)} sample metrics:")
                for metric in metrics:
                    critical = "⚠️ CRITICAL" if metric.is_critical() else ""
                    print(f"  {metric.timestamp.strftime('%H:%M')} | "
                          f"{metric.patient_id} | "
                          f"{metric.metric_type.value}: {metric.value} {metric.unit} "
                          f"{critical}")
            
            elif choice == "2":
                await simulate_realtime()
            
            elif choice == "3":
                test_critical_values()
            
            elif choice == "4":
                validate_custom()
            
            elif choice == "5":
                show_statistics()
            
            elif choice == "6":
                export_to_csv()
            
            elif choice == "7":
                # Stream from datasets
                import subprocess
                print("\n🌐 Launching dataset streaming demo...")
                subprocess.run([sys.executable, "scripts/test_dataset_streaming.py"])
            
            elif choice == "8":
                print("\n👋 Goodbye!")
                break
            
            else:
                print("❌ Invalid option")
            
            input("\nPress Enter to continue...")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            input("\nPress Enter to continue...")

if __name__ == "__main__":
    asyncio.run(main())