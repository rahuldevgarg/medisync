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

### Competition Details
- **Hackathon**: Google Cloud AI Accelerate
- **Challenge Track**: Fivetran Challenge
- **Prize Pool**: $50,000 (First Place: $12,500)
- **Submission Deadline**: October 24, 2025 @ 4:00pm CDT

### Documentation
- [Project Plan](./docs/PROJECT_PLAN.md)
- [Technical Architecture](./docs/TECHNICAL_ARCHITECTURE.md)
- [Development Guide](./docs/DEVELOPMENT_GUIDE.md)
- [Submission Checklist](./docs/SUBMISSION_CHECKLIST.md)

### Quick Start
```bash
# Clone repository
git clone <repo-url>
cd medisync-connector

# Setup environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run tests
python -m pytest

# Deploy connector
fivetran deploy
```

### Team
- Jonathan Muhire - Lead Developer

### License
MIT License - See [LICENSE](./LICENSE) for details