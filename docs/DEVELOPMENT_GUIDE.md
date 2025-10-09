# MediSync Development Guide

## Development Environment Setup

### Prerequisites
- Python 3.9-3.12 (3.12 recommended)
- Fivetran account (free trial available)
- Google Cloud account
- Git

### Initial Setup
```bash
# Clone repository
git clone <repository-url>
cd medisync-connector

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Setup pre-commit hooks
pre-commit install

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

## Code Style Guidelines

### Python Style
- Follow PEP 8
- Use type hints for all functions
- Maximum line length: 100 characters
- Use Black for formatting
- Use isort for import sorting

### Example Code Style
```python
from typing import Dict, List, Optional, Generator
from datetime import datetime
import asyncio

from fivetran_connector_sdk import Connector, Operations as op
import structlog

logger = structlog.get_logger(__name__)


class HealthDataProcessor:
    """Process and validate health metrics from IoT devices."""
    
    def __init__(self, config: Dict[str, str]) -> None:
        """Initialize processor with configuration.
        
        Args:
            config: Dictionary containing API keys and settings
        """
        self.config = config
        self._validate_config()
    
    async def process_metrics(
        self,
        raw_data: List[Dict[str, Any]]
    ) -> Generator[Dict[str, Any], None, None]:
        """Process raw health metrics.
        
        Args:
            raw_data: List of raw metric dictionaries
            
        Yields:
            Normalized and validated health metrics
            
        Raises:
            ValidationError: If data fails validation
        """
        for metric in raw_data:
            try:
                validated = await self._validate_metric(metric)
                normalized = self._normalize_metric(validated)
                yield normalized
            except ValidationError as e:
                logger.warning("metric_validation_failed", 
                    error=str(e),
                    metric=metric
                )
                continue
```

### Commit Message Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

Types: feat, fix, docs, style, refactor, test, chore

Example:
```
feat(terra): add Fitbit glucose monitor support

- Implement Fitbit API adapter
- Add glucose data normalization
- Include unit tests

Closes #123
```

## Project Structure

```
medisync-connector/
├── src/
│   ├── __init__.py
│   ├── connector.py          # Main Fivetran connector
│   ├── adapters/             # API adapters
│   │   ├── __init__.py
│   │   ├── base.py          # Abstract base adapter
│   │   ├── terra.py         # Terra API adapter
│   │   ├── mqtt.py          # MQTT adapter
│   │   └── igm.py           # iGM framework adapter
│   ├── models/               # Data models
│   │   ├── __init__.py
│   │   └── health_metrics.py
│   ├── validators/           # Data validators
│   │   ├── __init__.py
│   │   └── health_data.py
│   ├── utils/                # Utilities
│   │   ├── __init__.py
│   │   ├── crypto.py        # Encryption utilities
│   │   └── constants.py
│   └── config.py            # Configuration management
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── scripts/
│   ├── deploy.sh
│   └── test_connector.py
├── config/
│   └── schema.json          # Fivetran schema
├── docs/
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── pytest.ini
├── pyproject.toml
└── README.md
```

## Testing Guidelines

### Unit Tests
```python
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.adapters.terra import TerraAdapter
from src.models.health_metrics import HealthMetric


class TestTerraAdapter:
    @pytest.fixture
    def adapter(self):
        return TerraAdapter(api_key="test_key", dev_id="test_dev")
    
    @pytest.fixture
    def mock_terra_response(self):
        return {
            "user": {"user_id": "test_user"},
            "data": [{
                "glucose_data": {
                    "blood_glucose_samples": [{
                        "timestamp": "2025-10-09T12:00:00Z",
                        "glucose_mg_per_dL": 95.5
                    }]
                }
            }]
        }
    
    @patch('src.adapters.terra.Terra')
    async def test_fetch_glucose_data(self, mock_terra, adapter, mock_terra_response):
        """Test fetching glucose data from Terra API."""
        mock_terra.return_value.get_daily.return_value = mock_terra_response
        
        metrics = []
        async for metric in adapter.fetch_data({}):
            metrics.append(metric)
        
        assert len(metrics) == 1
        assert metrics[0].value == 95.5
        assert metrics[0].metric_type == "glucose"
```

### Integration Tests
```python
@pytest.mark.integration
class TestEndToEnd:
    async def test_full_sync_cycle(self, test_config):
        """Test complete sync from API to BigQuery."""
        connector = MediSyncConnector(test_config)
        
        # Run initial sync
        state = {}
        new_state = await connector.sync(state)
        
        # Verify data in BigQuery
        client = bigquery.Client()
        query = """
            SELECT COUNT(*) as count 
            FROM `project.dataset.health_metrics`
            WHERE DATE(_fivetran_synced) = CURRENT_DATE()
        """
        result = client.query(query).result()
        
        assert list(result)[0].count > 0
        assert new_state['last_sync_timestamp'] is not None
```

### Test Coverage Requirements
- Minimum 90% code coverage
- 100% coverage for critical paths
- All error cases must be tested

## API Integration Examples

### Terra API
```python
# Initialize Terra client
terra = Terra(api_key=os.getenv('TERRA_API_KEY'))

# Get user's glucose data
response = terra.get_daily(
    user_id="user_123",
    start_date="2025-10-01",
    end_date="2025-10-09",
    to_webhook=False
)

# Process glucose samples
for day_data in response['data']:
    for sample in day_data['glucose_data']['blood_glucose_samples']:
        yield {
            'timestamp': sample['timestamp'],
            'value': sample['glucose_mg_per_dL'],
            'unit': 'mg/dL'
        }
```

### MQTT Streaming
```python
import paho.mqtt.client as mqtt

def on_connect(client, userdata, flags, rc):
    client.subscribe("health/+/glucose")
    client.subscribe("health/+/heartrate")

def on_message(client, userdata, msg):
    topic_parts = msg.topic.split('/')
    device_id = topic_parts[1]
    metric_type = topic_parts[2]
    
    data = json.loads(msg.payload)
    
    # Process real-time health data
    process_metric({
        'device_id': device_id,
        'metric_type': metric_type,
        'value': data['value'],
        'timestamp': data['timestamp']
    })

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect("mqtt.broker.com", 1883, 60)
client.loop_forever()
```

## Debugging Tips

### Local Connector Testing
```bash
# Test connector locally
python scripts/test_connector.py

# Run with debug logging
LOG_LEVEL=DEBUG python -m src.connector

# Test specific adapter
python -m pytest tests/unit/adapters/test_terra.py -v
```

### Common Issues

1. **API Rate Limits**
   ```python
   # Implement exponential backoff
   @retry(
       stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=1, min=4, max=10)
   )
   async def api_call():
       return await client.get_data()
   ```

2. **Data Validation Errors**
   ```python
   # Log validation errors for debugging
   logger.error("validation_failed",
       metric_type=metric.metric_type,
       value=metric.value,
       valid_range=VALID_RANGES[metric.metric_type]
   )
   ```

3. **Memory Issues with Large Datasets**
   ```python
   # Use generators instead of lists
   def process_large_dataset(data):
       for chunk in chunks(data, size=1000):
           yield from process_chunk(chunk)
   ```

## Performance Optimization

### Async Processing
```python
async def fetch_all_sources(sources: List[str]) -> List[HealthMetric]:
    """Fetch data from all sources concurrently."""
    tasks = [
        fetch_source_data(source) 
        for source in sources
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    metrics = []
    for result in results:
        if isinstance(result, Exception):
            logger.error("source_fetch_failed", error=str(result))
            continue
        metrics.extend(result)
    
    return metrics
```

### Batch Operations
```python
def batch_upsert(records: List[Dict], table: str) -> Generator:
    """Batch records for efficient upserts."""
    for batch in chunks(records, BATCH_SIZE):
        yield op.upsert(table, batch)
```

## Security Best Practices

### API Key Management
```python
# Never hardcode API keys
api_key = os.getenv('TERRA_API_KEY')
if not api_key:
    raise ValueError("TERRA_API_KEY environment variable not set")

# Use key rotation
def get_current_api_key():
    """Get current API key with rotation support."""
    return secret_manager.get_latest_version('terra-api-key')
```

### Data Encryption
```python
from cryptography.fernet import Fernet

class EncryptedField:
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)
    
    def encrypt(self, value: str) -> str:
        return self.cipher.encrypt(value.encode()).decode()
    
    def decrypt(self, encrypted: str) -> str:
        return self.cipher.decrypt(encrypted.encode()).decode()
```

## Monitoring & Logging

### Structured Logging
```python
import structlog

logger = structlog.get_logger()

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

# Use structured logging
logger.info("sync_started",
    source="terra",
    patient_count=150,
    date_range={
        "start": "2025-10-01",
        "end": "2025-10-09"
    }
)
```

### Metrics Collection
```python
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
records_processed = Counter(
    'medisync_records_processed_total',
    'Total records processed',
    ['source', 'metric_type']
)

sync_duration = Histogram(
    'medisync_sync_duration_seconds',
    'Duration of sync operations',
    ['source']
)

active_connections = Gauge(
    'medisync_active_connections',
    'Number of active API connections',
    ['source']
)

# Use metrics
with sync_duration.labels(source='terra').time():
    records = await fetch_terra_data()
    
for record in records:
    records_processed.labels(
        source='terra',
        metric_type=record['type']
    ).inc()
```