# MediSync Connector

**A Fivetran Custom Connector for Healthcare IoT Data Integration**

## 🏆 Google Cloud AI Accelerate Hackathon - Fivetran Challenge

### Project Overview
MediSync is an innovative healthcare data pipeline that connects medical IoT devices (glucose monitors, heart rate sensors, blood pressure monitors) to Google Cloud's BigQuery for real-time health analytics powered by Vertex AI.

### Key Features
- 🩺 Real-time health metrics ingestion from multiple IoT sources
- 🔒 HIPAA-compliant data handling with encryption
- 📊 Automatic data normalization and validation  
- 🤖 AI-powered anomaly detection and predictive analytics
- 📱 Multi-device support through Terra API integration
- 🚨 Critical value alerting system
- 📈 Mock BigQuery for development/testing

### Supported Data Sources
- **Terra API**: Fitbit, Garmin, Apple Watch, and 50+ wearables
- **MQTT**: Real-time IoT device streaming
- **iGM Framework**: Blood glucose monitoring (98.82% accuracy)
- **HL7 FHIR**: Healthcare standards compliance

### Competition Details
- **Hackathon**: Google Cloud AI Accelerate
- **Challenge Track**: Fivetran Challenge  
- **Prize Pool**: $50,000 (First Place: $12,500)
- **Submission Deadline**: October 24, 2025 @ 4:00pm CDT

### Architecture
```
IoT Devices → Adapters → Fivetran SDK → BigQuery → Vertex AI → Alerts
     ↓            ↓           ↓            ↓           ↓         ↓
  Wearables    Terra API   Validation   Analytics   ML/AI   Dashboard
```

### Quick Start

#### Installation
```bash
# Clone repository
git clone https://github.com/Jonathan-321/medisync.git
cd medisync

# Setup environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set up configuration
cp .env.example .env
# Edit .env with your API keys
```

#### Run Demo
```bash
# Generate sample data and test the pipeline
python scripts/demo.py

# Run tests
python -m pytest tests/

# Test connector locally
python scripts/test_connector.py
```

#### Configuration
1. **Terra API** (optional): Get API key from [Terra](https://tryterra.co/)
2. **Google Cloud**: Set up project and BigQuery dataset
3. **MQTT Broker** (optional): Configure for real-time streaming

### Project Structure
```
medisync/
├── src/                    # Source code
│   ├── adapters/          # Data source adapters (Terra, MQTT)
│   ├── models/            # Health data models
│   ├── validators/        # Data validation logic
│   ├── integrations/      # BigQuery integration
│   └── connector.py       # Main Fivetran connector
├── tests/                 # Unit and integration tests
├── scripts/               # Utility scripts
│   ├── demo.py           # Demo with sample data
│   └── test_connector.py # Connector testing
├── docs/                  # Documentation
└── requirements.txt       # Dependencies
```

### Sample Output
```
🏥 MediSync Healthcare IoT Data Pipeline Demo
============================================================

📊 Setting up data warehouse...
   ✓ Created table: health_metrics

🔄 Generating demo health data...
   ✓ Generated 1505 health metrics

✅ Validating health data...
   ✓ Validated 1409 metrics
   ⚠️  Found 16 critical values

📈 Sample Health Metrics:
------------------------------------------------------------
Patient: PATIENT_001
  2025-10-08 18:00 | glucose: 95.5 mg/dL 
  2025-10-08 19:00 | heart_rate: 72 bpm
  2025-10-08 20:00 | oxygen_saturation: 98 %

🚨 Critical Alerts:
------------------------------------------------------------
  Patient PATIENT_002: glucose = 250 mg/dL at 2025-10-07T14:00:00
  Patient PATIENT_003: heart_rate = 140 bpm at 2025-10-06T10:30:00
```

### Documentation
- [Project Plan](./docs/PROJECT_PLAN.md) - 18-day development roadmap
- [Technical Architecture](./docs/TECHNICAL_ARCHITECTURE.md) - System design
- [Development Guide](./docs/DEVELOPMENT_GUIDE.md) - Coding standards
- [Submission Checklist](./docs/SUBMISSION_CHECKLIST.md) - Competition requirements
- [Contributing](./CONTRIBUTING.md) - Contribution guidelines

### Team
- Jonathan Muhire - Lead Developer

### License
MIT License - See [LICENSE](./LICENSE) for details

### Acknowledgments
- Fivetran for the Connector SDK
- Google Cloud for the AI Accelerate Hackathon
- Terra for wearable device API access