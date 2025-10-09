# MediSync Technical Architecture

## System Overview

```mermaid
graph TB
    subgraph "Data Sources"
        A[iGM Glucose Monitor] 
        B[Terra Wearables API]
        C[MQTT IoT Devices]
        D[HL7 FHIR Systems]
    end
    
    subgraph "MediSync Connector"
        E[API Adapters]
        F[Data Normalizer]
        G[Validation Engine]
        H[State Manager]
        I[Error Handler]
    end
    
    subgraph "Fivetran Platform"
        J[Connector SDK]
        K[Sync Engine]
        L[Monitoring]
    end
    
    subgraph "Google Cloud"
        M[BigQuery]
        N[Vertex AI]
        O[Cloud Functions]
        P[Data Studio]
    end
    
    A --> E
    B --> E
    C --> E
    D --> E
    E --> F
    F --> G
    G --> H
    H --> J
    J --> K
    K --> M
    M --> N
    N --> O
    M --> P
```

## Component Architecture

### 1. Data Source Adapters
```python
# Base adapter interface
class HealthDataAdapter(ABC):
    @abstractmethod
    async def fetch_data(self, state: dict) -> Generator[dict, None, None]:
        pass
    
    @abstractmethod
    def validate_config(self, config: dict) -> bool:
        pass
```

### 2. Data Models
```python
# Core health metric model
@dataclass
class HealthMetric:
    patient_id: str
    timestamp: datetime
    metric_type: MetricType
    value: float
    unit: str
    device_id: str
    confidence: float
    metadata: dict
```

### 3. Schema Design

#### BigQuery Tables

**health_metrics**
```sql
CREATE TABLE health_metrics (
    id STRING NOT NULL,
    patient_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    metric_type STRING NOT NULL,
    value NUMERIC NOT NULL,
    unit STRING NOT NULL,
    device_id STRING,
    confidence NUMERIC,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
    _fivetran_synced TIMESTAMP
);
```

**patient_profiles**
```sql
CREATE TABLE patient_profiles (
    patient_id STRING NOT NULL,
    age INT64,
    gender STRING,
    conditions ARRAY<STRING>,
    risk_scores JSON,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

**alerts**
```sql
CREATE TABLE alerts (
    alert_id STRING NOT NULL,
    patient_id STRING NOT NULL,
    alert_type STRING NOT NULL,
    severity STRING NOT NULL,
    message STRING,
    triggered_at TIMESTAMP,
    resolved_at TIMESTAMP,
    metadata JSON
);
```

### 4. API Integration Patterns

#### Terra API Integration
```python
class TerraAdapter(HealthDataAdapter):
    def __init__(self, api_key: str, dev_id: str):
        self.client = Terra(api_key=api_key, dev_id=dev_id)
    
    async def fetch_data(self, state: dict) -> Generator[dict, None, None]:
        # Fetch from multiple providers
        providers = ['FITBIT', 'GARMIN', 'APPLE', 'GOOGLE_FIT']
        
        for provider in providers:
            users = await self.client.list_users(provider)
            for user in users:
                data = await self.client.get_daily(
                    user_id=user.id,
                    start_date=state.get('last_sync_date'),
                    to_webhook=False
                )
                yield self.normalize_data(data)
```

#### MQTT Real-time Stream
```python
class MQTTAdapter(HealthDataAdapter):
    def __init__(self, broker: str, topics: List[str]):
        self.client = mqtt.Client()
        self.broker = broker
        self.topics = topics
        
    async def fetch_data(self, state: dict) -> Generator[dict, None, None]:
        # Subscribe to health data topics
        self.client.on_message = self.on_message
        self.client.connect(self.broker)
        
        for topic in self.topics:
            self.client.subscribe(topic)
```

### 5. Data Validation & Normalization

```python
class HealthDataValidator:
    VALID_RANGES = {
        'glucose': (0, 600),      # mg/dL
        'heart_rate': (20, 300),  # bpm
        'blood_pressure_systolic': (50, 300),
        'blood_pressure_diastolic': (30, 200),
        'spo2': (0, 100),         # percentage
        'temperature': (90, 110)   # Fahrenheit
    }
    
    def validate_metric(self, metric: HealthMetric) -> bool:
        if metric.metric_type not in self.VALID_RANGES:
            return True  # Unknown metrics pass through
            
        min_val, max_val = self.VALID_RANGES[metric.metric_type]
        return min_val <= metric.value <= max_val
```

### 6. State Management

```python
class StateManager:
    def __init__(self):
        self.state = {
            'last_sync_timestamps': {},
            'cursor_positions': {},
            'error_counts': {},
            'sync_statistics': {}
        }
    
    def get_checkpoint(self, source: str) -> dict:
        return self.state.get('last_sync_timestamps', {}).get(source, {})
    
    def save_checkpoint(self, source: str, timestamp: str):
        self.state['last_sync_timestamps'][source] = timestamp
```

### 7. Security & Compliance

#### Data Encryption
- All data encrypted in transit (TLS 1.3)
- Sensitive fields encrypted at rest
- API keys stored in secure vault

#### HIPAA Compliance
- Audit logging for all data access
- Patient ID anonymization option
- Data retention policies
- Access control lists

### 8. Performance Optimization

#### Batch Processing
```python
BATCH_SIZE = 1000
CONCURRENT_REQUESTS = 10

async def batch_process(items: List[dict]) -> None:
    batches = [items[i:i + BATCH_SIZE] 
               for i in range(0, len(items), BATCH_SIZE)]
    
    tasks = []
    semaphore = asyncio.Semaphore(CONCURRENT_REQUESTS)
    
    for batch in batches:
        task = process_batch_with_semaphore(batch, semaphore)
        tasks.append(task)
    
    await asyncio.gather(*tasks)
```

#### Caching Strategy
- Redis for API response caching
- 5-minute TTL for real-time data
- 1-hour TTL for historical data

### 9. Error Handling

```python
class ConnectorError(Exception):
    pass

class APIError(ConnectorError):
    def __init__(self, source: str, status_code: int, message: str):
        self.source = source
        self.status_code = status_code
        super().__init__(f"{source} API error {status_code}: {message}")

class ValidationError(ConnectorError):
    pass

class RateLimitError(ConnectorError):
    pass
```

### 10. Monitoring & Observability

#### Metrics
- Records processed per minute
- API response times
- Error rates by source
- Data quality scores

#### Logging
```python
import structlog

logger = structlog.get_logger()

logger.info("sync_started", 
    source="terra",
    patient_count=150,
    date_range="2025-10-01 to 2025-10-09"
)
```

## Deployment Architecture

### Local Development
```yaml
# docker-compose.yml
version: '3.8'
services:
  medisync:
    build: .
    environment:
      - FIVETRAN_API_KEY=${FIVETRAN_API_KEY}
      - TERRA_API_KEY=${TERRA_API_KEY}
    volumes:
      - ./src:/app/src
      
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
      
  mosquitto:
    image: eclipse-mosquitto
    ports:
      - "1883:1883"
```

### Production Deployment
- Fivetran managed infrastructure
- Auto-scaling based on data volume
- Multi-region failover
- 99.9% uptime SLA

## Testing Strategy

### Unit Tests
- 100% coverage for core logic
- Mock external APIs
- Property-based testing for validators

### Integration Tests
- Test against sandbox APIs
- End-to-end data flow validation
- Performance benchmarks

### Load Testing
- Simulate 10,000 devices
- 1M records per hour throughput
- Concurrent API stress tests