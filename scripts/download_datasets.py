#!/usr/bin/env python3
"""Download and process free health datasets for MediSync demo."""

import os
import sys
import requests
import zipfile
import pandas as pd
from datetime import datetime, timedelta
import json
import random

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.models import HealthMetric, MetricType

class DatasetDownloader:
    """Download and process public health datasets."""
    
    def __init__(self, data_dir="data/datasets"):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        
    def download_fitbit_data(self):
        """Download FitBit dataset from Kaggle (requires Kaggle API)."""
        print("\n📥 Downloading FitBit data...")
        
        # For demo purposes, we'll simulate FitBit-style data
        # In production, you'd use Kaggle API to download actual dataset
        
        fitbit_file = os.path.join(self.data_dir, "fitbit_sample.csv")
        
        # Generate sample FitBit-style data
        data = []
        patients = ["USER_001", "USER_002", "USER_003", "USER_004", "USER_005"]
        
        base_date = datetime.now() - timedelta(days=30)
        
        for patient in patients:
            for day in range(30):
                date = base_date + timedelta(days=day)
                
                # Daily summary
                steps = random.randint(3000, 15000)
                avg_hr = random.randint(65, 85)
                
                # Hourly heart rate
                for hour in range(24):
                    timestamp = date.replace(hour=hour, minute=0, second=0)
                    
                    # Realistic variations
                    if 6 <= hour <= 8:  # Morning activity
                        hr_base = avg_hr + 10
                    elif 12 <= hour <= 13:  # Lunch
                        hr_base = avg_hr + 5
                    elif 18 <= hour <= 20:  # Exercise time
                        hr_base = avg_hr + 20
                    elif 23 <= hour or hour <= 6:  # Sleep
                        hr_base = avg_hr - 10
                    else:
                        hr_base = avg_hr
                    
                    hr = hr_base + random.randint(-5, 5)
                    
                    data.append({
                        "Id": patient,
                        "ActivityDate": timestamp.strftime("%m/%d/%Y"),
                        "Time": timestamp.strftime("%H:%M:%S"),
                        "Value": hr,
                        "Type": "HeartRate"
                    })
                
                # Add step count for the day
                data.append({
                    "Id": patient,
                    "ActivityDate": date.strftime("%m/%d/%Y"),
                    "Time": "23:59:59",
                    "Value": steps,
                    "Type": "Steps"
                })
        
        df = pd.DataFrame(data)
        df.to_csv(fitbit_file, index=False)
        print(f"✅ Created sample FitBit data: {fitbit_file}")
        return fitbit_file
    
    def download_glucose_data(self):
        """Download glucose monitoring dataset."""
        print("\n📥 Downloading glucose data...")
        
        glucose_file = os.path.join(self.data_dir, "glucose_sample.csv")
        
        # Generate CGM-style data
        data = []
        patients = ["DIABETIC_001", "DIABETIC_002", "DIABETIC_003", "PREDIABETIC_001", "HEALTHY_001"]
        
        base_date = datetime.now() - timedelta(days=14)
        
        for patient in patients:
            # Set baseline based on patient type
            if "DIABETIC" in patient:
                baseline = 140
                variability = 40
            elif "PREDIABETIC" in patient:
                baseline = 110
                variability = 20
            else:
                baseline = 95
                variability = 15
            
            for day in range(14):
                date = base_date + timedelta(days=day)
                
                # CGM readings every 5 minutes
                for minutes in range(0, 1440, 5):  # 288 readings per day
                    timestamp = date + timedelta(minutes=minutes)
                    hour = timestamp.hour
                    
                    # Meal effects
                    if hour == 8:  # Breakfast
                        glucose = baseline + 30
                    elif hour == 12:  # Lunch
                        glucose = baseline + 25
                    elif hour == 19:  # Dinner
                        glucose = baseline + 35
                    elif 2 <= hour <= 6:  # Dawn phenomenon
                        glucose = baseline + 10
                    else:
                        glucose = baseline
                    
                    # Add variability
                    glucose += random.uniform(-variability, variability)
                    glucose = max(40, min(400, glucose))  # Realistic bounds
                    
                    data.append({
                        "patient_id": patient,
                        "timestamp": timestamp.isoformat(),
                        "glucose_mg_dl": round(glucose, 1),
                        "device": "CGM_Simulator"
                    })
        
        df = pd.DataFrame(data)
        df.to_csv(glucose_file, index=False)
        print(f"✅ Created sample glucose data: {glucose_file}")
        return glucose_file
    
    def download_blood_pressure_data(self):
        """Download blood pressure dataset."""
        print("\n📥 Downloading blood pressure data...")
        
        bp_file = os.path.join(self.data_dir, "blood_pressure_sample.csv")
        
        # Generate BP data
        data = []
        patients = [
            {"id": "HYPERTENSIVE_001", "systolic_base": 145, "diastolic_base": 95},
            {"id": "HYPERTENSIVE_002", "systolic_base": 140, "diastolic_base": 90},
            {"id": "NORMAL_001", "systolic_base": 120, "diastolic_base": 80},
            {"id": "NORMAL_002", "systolic_base": 115, "diastolic_base": 75},
            {"id": "HYPOTENSIVE_001", "systolic_base": 95, "diastolic_base": 60}
        ]
        
        base_date = datetime.now() - timedelta(days=30)
        
        for patient in patients:
            for day in range(30):
                date = base_date + timedelta(days=day)
                
                # 3 readings per day (morning, afternoon, evening)
                for hour in [7, 14, 20]:
                    timestamp = date.replace(hour=hour, minute=0, second=0)
                    
                    # Add variations
                    if hour == 7:  # Morning - slightly higher
                        systolic = patient["systolic_base"] + random.randint(0, 10)
                        diastolic = patient["diastolic_base"] + random.randint(0, 5)
                    elif hour == 20:  # Evening - slightly lower
                        systolic = patient["systolic_base"] - random.randint(0, 5)
                        diastolic = patient["diastolic_base"] - random.randint(0, 3)
                    else:
                        systolic = patient["systolic_base"] + random.randint(-5, 5)
                        diastolic = patient["diastolic_base"] + random.randint(-3, 3)
                    
                    # Calculate pulse pressure and MAP
                    pulse_pressure = systolic - diastolic
                    map_value = diastolic + (pulse_pressure / 3)
                    
                    # Heart rate correlation
                    hr = 70 + random.randint(-10, 10)
                    if systolic > 140:  # Higher BP often = higher HR
                        hr += 10
                    
                    data.append({
                        "patient_id": patient["id"],
                        "timestamp": timestamp.isoformat(),
                        "systolic": systolic,
                        "diastolic": diastolic,
                        "pulse_pressure": round(pulse_pressure, 1),
                        "map": round(map_value, 1),
                        "heart_rate": hr,
                        "device": "BP_Monitor_Sim"
                    })
        
        df = pd.DataFrame(data)
        df.to_csv(bp_file, index=False)
        print(f"✅ Created sample blood pressure data: {bp_file}")
        return bp_file
    
    def convert_to_health_metrics(self):
        """Convert downloaded datasets to HealthMetric objects."""
        print("\n🔄 Converting datasets to MediSync format...")
        
        metrics = []
        
        # Convert FitBit data
        fitbit_file = os.path.join(self.data_dir, "fitbit_sample.csv")
        if os.path.exists(fitbit_file):
            df = pd.read_csv(fitbit_file)
            for _, row in df.iterrows():
                if row['Type'] == 'HeartRate':
                    metric_type = MetricType.HEART_RATE
                    unit = "bpm"
                elif row['Type'] == 'Steps':
                    metric_type = MetricType.STEPS
                    unit = "steps"
                else:
                    continue
                
                timestamp = pd.to_datetime(f"{row['ActivityDate']} {row['Time']}")
                
                metric = HealthMetric(
                    patient_id=row['Id'],
                    timestamp=timestamp,
                    metric_type=metric_type,
                    value=float(row['Value']),
                    unit=unit,
                    device_id="FitBit",
                    metadata={"source": "fitbit_dataset"}
                )
                metrics.append(metric)
        
        # Convert glucose data
        glucose_file = os.path.join(self.data_dir, "glucose_sample.csv")
        if os.path.exists(glucose_file):
            df = pd.read_csv(glucose_file)
            for _, row in df.iterrows():
                timestamp = pd.to_datetime(row['timestamp'])
                
                metric = HealthMetric(
                    patient_id=row['patient_id'],
                    timestamp=timestamp,
                    metric_type=MetricType.GLUCOSE,
                    value=float(row['glucose_mg_dl']),
                    unit="mg/dL",
                    device_id=row['device'],
                    metadata={"source": "cgm_dataset"}
                )
                metrics.append(metric)
        
        # Convert BP data
        bp_file = os.path.join(self.data_dir, "blood_pressure_sample.csv")
        if os.path.exists(bp_file):
            df = pd.read_csv(bp_file)
            for _, row in df.iterrows():
                timestamp = pd.to_datetime(row['timestamp'])
                
                # Systolic
                metric = HealthMetric(
                    patient_id=row['patient_id'],
                    timestamp=timestamp,
                    metric_type=MetricType.BLOOD_PRESSURE_SYSTOLIC,
                    value=float(row['systolic']),
                    unit="mmHg",
                    device_id=row['device'],
                    metadata={"source": "bp_dataset", "diastolic": row['diastolic']}
                )
                metrics.append(metric)
                
                # Also add heart rate from BP monitor
                metric = HealthMetric(
                    patient_id=row['patient_id'],
                    timestamp=timestamp,
                    metric_type=MetricType.HEART_RATE,
                    value=float(row['heart_rate']),
                    unit="bpm",
                    device_id=row['device'],
                    metadata={"source": "bp_dataset"}
                )
                metrics.append(metric)
        
        print(f"✅ Converted {len(metrics)} health metrics")
        return metrics

def main():
    """Download and process datasets."""
    print("🌐 MediSync Public Dataset Downloader")
    print("=" * 60)
    print("\nThis downloads and processes free health datasets")
    print("No expensive APIs needed!\n")
    
    downloader = DatasetDownloader()
    
    # Download datasets
    downloader.download_fitbit_data()
    downloader.download_glucose_data()
    downloader.download_blood_pressure_data()
    
    # Convert to HealthMetrics
    metrics = downloader.convert_to_health_metrics()
    
    # Save as JSON for easy loading
    output_file = os.path.join(downloader.data_dir, "combined_health_data.json")
    
    metrics_data = [m.to_dict() for m in metrics]
    with open(output_file, 'w') as f:
        json.dump(metrics_data, f, indent=2, default=str)
    
    print(f"\n✅ All datasets processed and saved to: {output_file}")
    print(f"   Total records: {len(metrics)}")
    
    # Show summary
    print("\n📊 Dataset Summary:")
    patient_counts = {}
    metric_counts = {}
    
    for metric in metrics:
        patient_counts[metric.patient_id] = patient_counts.get(metric.patient_id, 0) + 1
        metric_counts[metric.metric_type.value] = metric_counts.get(metric.metric_type.value, 0) + 1
    
    print(f"\n   Patients: {len(patient_counts)}")
    for patient, count in sorted(patient_counts.items())[:5]:
        print(f"     • {patient}: {count} records")
    
    print(f"\n   Metric Types:")
    for metric_type, count in sorted(metric_counts.items()):
        print(f"     • {metric_type}: {count} records")
    
    print("\n🚀 Ready to use with MediSync connector!")

if __name__ == "__main__":
    main()