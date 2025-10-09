# MediSync Connector Testing Guide

## Overview
MediSync is a Fivetran connector that syncs health data from IoT devices to BigQuery. It's not a traditional web app - it's a data pipeline service.

## Quick Test (No Setup Required)

### 1. Run the Demo
```bash
# Activate virtual environment
source venv/bin/activate

# Run the demo
python scripts/demo.py
```

This will:
- Generate 1,505 health metrics for 5 patients
- Validate the data (detect critical values)
- Store in mock BigQuery
- Show sample data and alerts

### 2. Test the Connector Schema
```bash
# Test connector schema definition
python scripts/test_connector.py
```

This validates the connector configuration.

### 3. Run Unit Tests
```bash
# Run all tests
python -m pytest tests/ -v

# Run with coverage (install pytest-cov first)
pip install pytest-cov
python -m pytest tests/ --cov=src --cov-report=html
```

## Advanced Testing (With Real Data Sources)

### Option 1: Terra API (Wearables)
1. Get Terra API credentials from https://tryterra.co/
2. Update `.env` file:
```
TERRA_API_KEY=your_api_key_here
TERRA_DEV_ID=your_dev_id_here
TERRA_SECRET=your_secret_here
```

3. Create test script:
```python
# test_terra.py
import asyncio
from src.adapters.terra import TerraAdapter

async def test_terra():
    adapter = TerraAdapter()
    async for metric in adapter.fetch_data({}):
        print(f"Got metric: {metric}")

asyncio.run(test_terra())
```

### Option 2: MQTT IoT Devices
1. Set up MQTT broker (or use public test broker):
```bash
# Install mosquitto
brew install mosquitto

# Start broker
mosquitto
```

2. Update `.env`:
```
MQTT_BROKER=localhost
MQTT_PORT=1883
```

3. Publish test data:
```python
# publish_test_data.py
import json
import time
import random
import paho.mqtt.client as mqtt

client = mqtt.Client()
client.connect("localhost", 1883, 60)

while True:
    # Simulate glucose monitor
    glucose_data = {
        "patient_id": "TEST_001",
        "value": random.uniform(80, 120),
        "unit": "mg/dL",
        "timestamp": time.time()
    }
    client.publish("health/device001/glucose", json.dumps(glucose_data))
    
    # Simulate heart rate monitor
    hr_data = {
        "patient_id": "TEST_001", 
        "value": random.uniform(60, 90),
        "unit": "bpm",
        "timestamp": time.time()
    }
    client.publish("health/device002/heartrate", json.dumps(hr_data))
    
    time.sleep(5)
```

4. Test MQTT adapter:
```python
# test_mqtt.py
import asyncio
from src.adapters.mqtt import MQTTAdapter

async def test_mqtt():
    adapter = MQTTAdapter(
        broker="localhost",
        port=1883,
        topics=["health/+/+"]
    )
    await adapter.connect()
    
    async for metric in adapter.fetch_data({}):
        print(f"Received: {metric}")

asyncio.run(test_mqtt())
```

### Option 3: Real Google BigQuery
1. Set up Google Cloud project
2. Create BigQuery dataset
3. Update `.env`:
```
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_DATASET=health_data
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

4. Install GCP dependencies:
```bash
pip install -r requirements-gcp.txt
```

5. Modify demo to use real BigQuery:
```python
# In scripts/demo.py, comment out mock and use real:
# from src.integrations import MockBigQueryClient
from google.cloud import bigquery
client = bigquery.Client()
```

## Testing Fivetran Integration

### Local Fivetran Testing
```bash
# Install Fivetran SDK tester
pip install fivetran-connector-sdk

# Test connector locally
fivetran test --connector connector.py
```

### Deploy to Fivetran
1. Package connector:
```bash
fivetran package --connector src/connector.py
```

2. Upload to Fivetran platform
3. Configure destination (BigQuery)
4. Run initial sync

## Test Scenarios

### 1. Data Generation Test
```python
# test_scenarios.py
from scripts.demo import generate_demo_data

# Test different patient counts
data = generate_demo_data(num_patients=10, days=30)
print(f"Generated {len(data)} metrics")

# Check critical values
critical = [m for m in data if m.is_critical()]
print(f"Found {len(critical)} critical readings")
```

### 2. Validation Test
```python
from src.validators import HealthDataValidator
from src.models import HealthMetric, MetricType
from datetime import datetime

validator = HealthDataValidator()

# Test edge cases
test_cases = [
    {"value": -10, "type": MetricType.GLUCOSE},  # Negative
    {"value": 1000, "type": MetricType.HEART_RATE},  # Too high
    {"value": 110, "type": MetricType.OXYGEN_SATURATION},  # Over 100%
]

for case in test_cases:
    metric = HealthMetric(
        patient_id="TEST",
        timestamp=datetime.now(),
        metric_type=case["type"],
        value=case["value"],
        unit="test"
    )
    result = validator.validate_metric(metric)
    print(f"{case}: Valid={result}")
```

### 3. Performance Test
```python
import time

start = time.time()
data = generate_demo_data(num_patients=100, days=365)
end = time.time()

print(f"Generated {len(data)} metrics in {end-start:.2f} seconds")
print(f"Rate: {len(data)/(end-start):.0f} metrics/second")
```

## Monitoring & Debugging

### Enable Debug Logging
```python
# Add to .env
LOG_LEVEL=DEBUG

# Or in code
import structlog
structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG)
)
```

### Check Connector State
```python
# View state file
cat connector_state.json
```

### Monitor Real-time Data
```bash
# If using MQTT, monitor all health topics
mosquitto_sub -h localhost -t "health/#" -v
```

## Common Issues

1. **No data showing**: Check API keys in `.env`
2. **Validation errors**: Check metric ranges in `src/validators/health_data.py`
3. **Connection failed**: Verify MQTT broker or API endpoints
4. **Import errors**: Ensure virtual environment is activated

## Next Steps

1. **For Competition**: Create demo video showing:
   - Real wearable data ingestion
   - Critical alert detection
   - BigQuery dashboard

2. **For Production**:
   - Set up monitoring
   - Configure alerting
   - Add more device types
   - Implement data retention policies