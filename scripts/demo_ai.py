#!/usr/bin/env python3
"""Demo script showcasing AI-powered features."""

import asyncio
import sys
import os
from datetime import datetime, timedelta
import random

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import HealthMetric, MetricType
from src.ai import AnomalyDetector
from src.validators import HealthDataValidator
from src.integrations import MockBigQueryClient


def generate_patient_scenario():
    """Generate a patient with developing health issues."""
    metrics = []
    patient_id = "PATIENT_DEMO_001"
    base_time = datetime.now() - timedelta(hours=24)
    
    # Normal baseline (first 12 hours)
    for hour in range(12):
        timestamp = base_time + timedelta(hours=hour)
        
        # Normal glucose
        metrics.append(HealthMetric(
            patient_id=patient_id,
            timestamp=timestamp,
            metric_type=MetricType.GLUCOSE,
            value=random.uniform(85, 110),
            unit="mg/dL",
            device_id="CGM_001"
        ))
        
        # Normal heart rate
        metrics.append(HealthMetric(
            patient_id=patient_id,
            timestamp=timestamp,
            metric_type=MetricType.HEART_RATE,
            value=random.uniform(65, 80),
            unit="bpm",
            device_id="WATCH_001"
        ))
        
        # Normal O2
        if hour % 2 == 0:  # Every 2 hours
            metrics.append(HealthMetric(
                patient_id=patient_id,
                timestamp=timestamp,
                metric_type=MetricType.OXYGEN_SATURATION,
                value=random.uniform(96, 99),
                unit="%",
                device_id="PULSE_OX_001"
            ))
    
    # Developing issues (next 12 hours)
    for hour in range(12, 24):
        timestamp = base_time + timedelta(hours=hour)
        severity = (hour - 12) / 12  # Gradually worsen
        
        # Rising glucose (developing hyperglycemia)
        glucose = 110 + (severity * 100)  # 110 -> 210
        metrics.append(HealthMetric(
            patient_id=patient_id,
            timestamp=timestamp,
            metric_type=MetricType.GLUCOSE,
            value=glucose + random.uniform(-10, 10),
            unit="mg/dL",
            device_id="CGM_001"
        ))
        
        # Increasing heart rate (stress response)
        hr = 80 + (severity * 40)  # 80 -> 120
        metrics.append(HealthMetric(
            patient_id=patient_id,
            timestamp=timestamp,
            metric_type=MetricType.HEART_RATE,
            value=hr + random.uniform(-5, 5),
            unit="bpm",
            device_id="WATCH_001"
        ))
        
        # Dropping O2 (respiratory issue)
        if hour % 2 == 0:
            o2 = 98 - (severity * 8)  # 98 -> 90
            metrics.append(HealthMetric(
                patient_id=patient_id,
                timestamp=timestamp,
                metric_type=MetricType.OXYGEN_SATURATION,
                value=o2 + random.uniform(-1, 1),
                unit="%",
                device_id="PULSE_OX_001"
            ))
    
    return metrics


async def run_ai_demo():
    """Run AI-powered health monitoring demo."""
    print("\n🤖 MediSync AI-Powered Health Monitoring Demo")
    print("=" * 60)
    
    # Initialize components
    detector = AnomalyDetector(sensitivity=2.0)
    validator = HealthDataValidator()
    bigquery = MockBigQueryClient("demo-project", "health_ai")
    
    print("\n📊 Generating 24-hour patient scenario...")
    metrics = generate_patient_scenario()
    print(f"✅ Generated {len(metrics)} health metrics")
    
    print("\n🔍 Running AI Analysis...")
    print("-" * 60)
    
    alerts = []
    anomaly_count = 0
    
    # Process metrics chronologically
    for i, metric in enumerate(metrics):
        # Validate
        if not validator.validate_metric(metric):
            continue
            
        # Detect anomalies
        is_anomaly, score, reason = detector.detect_anomaly(metric)
        
        # Generate alerts
        alert = detector.generate_alerts(metric)
        if alert:
            alerts.append(alert)
            anomaly_count += 1
            
            # Show real-time alert
            hour = (metric.timestamp - metrics[0].timestamp).total_seconds() / 3600
            print(f"\n⚠️  Hour {hour:.0f}: {alert.severity.upper()} ALERT")
            print(f"   Patient: {alert.patient_id}")
            print(f"   Issue: {alert.message}")
            print(f"   Action: {alert.recommended_action}")
            print(f"   Z-Score: {alert.metric_data.get('z_score', 0)}")
        
        # Store in BigQuery
        bigquery.insert_rows("health_metrics", [metric.to_dict()])
        if alert:
            bigquery.insert_rows("alerts", [alert.to_dict()])
            
    # Pattern analysis
    print("\n\n🔬 Pattern Analysis...")
    print("-" * 60)
    pattern_anomalies = detector.detect_pattern_anomaly(metrics)
    
    for anomaly in pattern_anomalies:
        print(f"\n📈 {anomaly['type'].replace('_', ' ').title()}")
        print(f"   Severity: {anomaly['severity']}")
        print(f"   Details: {anomaly['message']}")
    
    # Risk prediction
    print("\n\n🎯 AI Risk Predictions...")
    print("-" * 60)
    risk_scores = detector.predict_risk("PATIENT_DEMO_001")
    
    for condition, risk in risk_scores.items():
        if risk > 0:
            emoji = "🔴" if risk > 50 else "🟡" if risk > 20 else "🟢"
            print(f"{emoji} {condition.replace('_', ' ').title()}: {risk:.1f}% risk")
    
    # Summary
    print("\n\n📊 Analysis Summary")
    print("-" * 60)
    print(f"Total metrics analyzed: {len(metrics)}")
    print(f"Anomalies detected: {anomaly_count}")
    print(f"Alerts generated: {len(alerts)}")
    
    if alerts:
        critical_alerts = [a for a in alerts if a.severity == "critical"]
        high_alerts = [a for a in alerts if a.severity == "high"]
        print(f"\nAlert breakdown:")
        print(f"  🔴 Critical: {len(critical_alerts)}")
        print(f"  🟠 High: {len(high_alerts)}")
        print(f"  🟡 Medium: {len(alerts) - len(critical_alerts) - len(high_alerts)}")
    
    print("\n✨ AI Features Demonstrated:")
    print("  ✅ Real-time anomaly detection using statistical analysis")
    print("  ✅ Pattern recognition across multiple metrics")
    print("  ✅ Predictive risk scoring for health conditions")
    print("  ✅ Automated alert generation with recommendations")
    print("  ✅ Adaptive baselines for personalized thresholds")
    
    print("\n🏁 Demo completed!")
    

if __name__ == "__main__":
    asyncio.run(run_ai_demo())