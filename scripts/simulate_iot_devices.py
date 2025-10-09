#!/usr/bin/env python3
"""Simulate IoT health devices sending data via MQTT - FREE alternative to Terra."""

import json
import time
import random
import threading
from datetime import datetime
import paho.mqtt.client as mqtt

class VirtualHealthDevice:
    """Simulates a health monitoring device."""
    
    def __init__(self, device_id, patient_id, device_type):
        self.device_id = device_id
        self.patient_id = patient_id
        self.device_type = device_type
        self.client = None
        
        # Device-specific configurations
        self.configs = {
            "glucose_monitor": {
                "topic": f"health/{device_id}/glucose",
                "value_range": (70, 140),
                "unit": "mg/dL",
                "interval": 3600  # Every hour
            },
            "heart_monitor": {
                "topic": f"health/{device_id}/heartrate",
                "value_range": (60, 100),
                "unit": "bpm",
                "interval": 60  # Every minute
            },
            "bp_monitor": {
                "topic": f"health/{device_id}/bloodpressure",
                "value_range": (110, 130),
                "unit": "mmHg",
                "interval": 7200  # Every 2 hours
            },
            "pulse_ox": {
                "topic": f"health/{device_id}/oxygen",
                "value_range": (94, 100),
                "unit": "%",
                "interval": 300  # Every 5 minutes
            }
        }
        
        self.config = self.configs[device_type]
        
    def connect(self, broker="localhost", port=1883):
        """Connect to MQTT broker."""
        self.client = mqtt.Client(client_id=f"{self.device_id}_client")
        self.client.on_connect = self.on_connect
        self.client.connect(broker, port, 60)
        self.client.loop_start()
        
    def on_connect(self, client, userdata, flags, rc):
        """Called when connected to MQTT."""
        print(f"✅ {self.device_id} connected (rc: {rc})")
        
    def generate_reading(self):
        """Generate a realistic health reading."""
        base_value = random.uniform(*self.config["value_range"])
        
        # Add realistic variations
        hour = datetime.now().hour
        
        if self.device_type == "glucose_monitor":
            # Higher after meals (8am, 1pm, 7pm)
            if hour in [8, 13, 19]:
                base_value *= 1.15
        elif self.device_type == "heart_monitor":
            # Higher during day, lower at night
            if 6 <= hour <= 22:
                base_value *= 1.1
            else:
                base_value *= 0.9
                
        # Add some noise
        value = base_value + random.uniform(-5, 5)
        value = max(self.config["value_range"][0], min(value, self.config["value_range"][1] * 1.2))
        
        return {
            "patient_id": self.patient_id,
            "device_id": self.device_id,
            "timestamp": datetime.now().isoformat(),
            "value": round(value, 1),
            "unit": self.config["unit"],
            "confidence": round(random.uniform(0.95, 0.99), 2)
        }
        
    def start_streaming(self):
        """Start streaming data."""
        def stream():
            while True:
                try:
                    reading = self.generate_reading()
                    
                    # Occasionally generate critical values
                    if random.random() < 0.05:  # 5% chance
                        if self.device_type == "glucose_monitor":
                            reading["value"] = random.choice([55, 250])
                        elif self.device_type == "heart_monitor":
                            reading["value"] = random.choice([45, 150])
                        elif self.device_type == "pulse_ox":
                            reading["value"] = random.choice([88, 91])
                    
                    # Publish to MQTT
                    if self.client:
                        self.client.publish(
                            self.config["topic"],
                            json.dumps(reading),
                            qos=1
                        )
                        
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    status = "⚠️ CRITICAL" if self.is_critical(reading["value"]) else "✅"
                    print(f"[{timestamp}] {self.device_id}: {reading['value']} {reading['unit']} {status}")
                    
                    # Wait for next reading
                    time.sleep(self.config["interval"])
                    
                except Exception as e:
                    print(f"❌ Error in {self.device_id}: {e}")
                    time.sleep(10)
        
        thread = threading.Thread(target=stream, daemon=True)
        thread.start()
        
    def is_critical(self, value):
        """Check if value is critical."""
        critical_ranges = {
            "glucose_monitor": (70, 180),
            "heart_monitor": (50, 120),
            "bp_monitor": (90, 140),
            "pulse_ox": (90, 100)
        }
        
        range_min, range_max = critical_ranges[self.device_type]
        return value < range_min or value > range_max

def main():
    """Run IoT device simulation."""
    print("🏥 MediSync IoT Device Simulator")
    print("=" * 60)
    print("\nThis simulates real medical devices sending data via MQTT")
    print("It's a FREE alternative to expensive APIs like Terra\n")
    
    # Check if user wants to use public broker
    use_public = input("Use public MQTT broker? (y/n, default=y): ").lower() or 'y'
    
    if use_public == 'y':
        broker = "test.mosquitto.org"
        port = 1883
        print(f"\n✅ Using public broker: {broker}")
        print("   No setup required!")
    else:
        broker = input("MQTT broker (default=localhost): ") or "localhost"
        port = int(input("MQTT port (default=1883): ") or "1883")
    
    # Create virtual patients
    patients = [
        ("PATIENT_001", "John Doe"),
        ("PATIENT_002", "Jane Smith"),
        ("PATIENT_003", "Bob Johnson")
    ]
    
    # Create devices
    devices = []
    device_count = 1
    
    for patient_id, patient_name in patients:
        print(f"\n👤 Creating devices for {patient_name} ({patient_id}):")
        
        # Each patient gets multiple devices
        for device_type in ["glucose_monitor", "heart_monitor", "pulse_ox"]:
            device_id = f"DEVICE_{device_count:03d}"
            device = VirtualHealthDevice(device_id, patient_id, device_type)
            device.connect(broker, port)
            devices.append(device)
            print(f"   • {device_type}: {device_id}")
            device_count += 1
    
    print("\n🚀 Starting data streams...\n")
    
    # Start all devices
    for device in devices:
        device.start_streaming()
        time.sleep(0.5)  # Stagger starts
    
    print("\n📊 Devices are now streaming! Data published to:")
    print(f"   Broker: {broker}:{port}")
    print("   Topics: health/+/+")
    print("\n💡 To receive this data:")
    print("   1. Run the MQTT adapter: python test_mqtt.py")
    print("   2. Or subscribe: mosquitto_sub -h {broker} -t 'health/#'")
    print("\n   Press Ctrl+C to stop...\n")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n✋ Stopping simulation...")
        print("✅ Simulation stopped")

if __name__ == "__main__":
    main()