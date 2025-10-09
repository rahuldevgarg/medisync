#!/usr/bin/env python3
"""Test dataset streaming with real-time simulation."""

import asyncio
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.adapters.dataset import DatasetAdapter
from src.validators import HealthDataValidator
from src.integrations import MockBigQueryClient

async def main():
    """Run dataset streaming demo."""
    print("🏥 MediSync Dataset Streaming Demo")
    print("=" * 60)
    print("\nUsing FREE public health datasets!")
    print("No expensive APIs required 🎉\n")
    
    # Initialize components
    adapter = DatasetAdapter()
    validator = HealthDataValidator()
    bigquery = MockBigQueryClient("demo-project", "health_data")
    
    # Get dataset summary
    await adapter.connect()
    summary = adapter.get_summary()
    
    print("📊 Dataset Summary:")
    print(f"   Total records: {summary['total_records']:,}")
    print(f"   Patients: {summary['patients']}")
    print(f"   Metric types: {', '.join(summary['metric_types'])}")
    print(f"   Date range: {summary['date_range']['start'][:10]} to {summary['date_range']['end'][:10]}")
    
    # Ask user for mode
    print("\n🎮 Streaming Mode Options:")
    print("1. Real-time simulation (1 hour of data per minute)")
    print("2. Fast playback (10 minutes of data per second)")
    print("3. Instant (load all data at once)")
    
    mode = input("\nSelect mode (1-3, default=2): ") or "2"
    
    if mode == "1":
        adapter.enable_realtime_mode(speed=60)
        print("\n▶️  Starting real-time simulation (60x speed)...")
    elif mode == "2":
        adapter.enable_realtime_mode(speed=3600)
        print("\n⏩ Starting fast playback (3600x speed)...")
    else:
        print("\n⚡ Loading all data instantly...")
    
    print("\nPress Ctrl+C to stop\n")
    
    # Track stats
    stats = {
        "total": 0,
        "critical": 0,
        "by_patient": {},
        "by_type": {}
    }
    
    try:
        # Stream data
        start_time = datetime.now()
        last_display = start_time
        
        async for metric in adapter.fetch_data({}):
            # Validate
            if validator.validate_metric(metric):
                stats["total"] += 1
                
                # Track by patient
                if metric.patient_id not in stats["by_patient"]:
                    stats["by_patient"][metric.patient_id] = 0
                stats["by_patient"][metric.patient_id] += 1
                
                # Track by type
                if metric.metric_type.value not in stats["by_type"]:
                    stats["by_type"][metric.metric_type.value] = 0
                stats["by_type"][metric.metric_type.value] += 1
                
                # Check critical
                if metric.is_critical():
                    stats["critical"] += 1
                    print(f"\n🚨 CRITICAL: {metric.patient_id} | {metric.metric_type.value} = {metric.value} {metric.unit}")
                
                # Store in BigQuery
                bigquery.insert_rows("health_metrics", [metric.to_dict()])
                
                # Display progress every second
                now = datetime.now()
                if (now - last_display).total_seconds() >= 1:
                    elapsed = (now - start_time).total_seconds()
                    rate = stats["total"] / elapsed if elapsed > 0 else 0
                    
                    print(f"\r📈 Processed: {stats['total']:,} records | "
                          f"Rate: {rate:.0f}/sec | "
                          f"Critical: {stats['critical']} | "
                          f"Latest: {metric.patient_id} - {metric.metric_type.value}", 
                          end='', flush=True)
                    
                    last_display = now
        
        print("\n\n✅ Streaming completed!")
        
    except KeyboardInterrupt:
        print("\n\n✋ Streaming stopped by user")
    
    # Final stats
    print(f"\n📊 Final Statistics:")
    print(f"   Total processed: {stats['total']:,}")
    print(f"   Critical values: {stats['critical']}")
    print(f"   Processing time: {(datetime.now() - start_time).total_seconds():.1f} seconds")
    
    print(f"\n👥 By Patient (top 5):")
    for patient, count in sorted(stats["by_patient"].items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"   {patient}: {count:,} records")
    
    print(f"\n📏 By Metric Type:")
    for metric_type, count in sorted(stats["by_type"].items(), key=lambda x: x[1], reverse=True):
        print(f"   {metric_type}: {count:,} records")
    
    print("\n✨ Demo completed!")
    print("\n💡 Next steps:")
    print("   1. This data can be used for the Fivetran connector demo")
    print("   2. Show judges how MediSync works with real health data")
    print("   3. Mention that production would use Terra API or real devices")

if __name__ == "__main__":
    asyncio.run(main())