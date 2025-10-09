# MediSync Demo Video Script (3 minutes)

## Pre-Recording Setup
```bash
# Terminal 1 - Start services
source venv/bin/activate
clear

# Terminal 2 - Dashboard (if needed)
# Prepare browser with GitHub repo open

# Have these ready:
# - VS Code with key files open
# - Dataset streaming running
# - AI demo ready to run
```

---

## 🎬 SCRIPT

### [0:00-0:30] Introduction & Problem Statement

**[Scene: MediSync Logo/Title Card]**

"Hi, I'm Jonathan, and I'd like to introduce MediSync - an AI-powered healthcare data pipeline built for the Google Cloud AI Accelerate Hackathon, Fivetran Challenge."

**[Scene: Show healthcare dashboard with multiple device types]**

"Healthcare providers today face a critical challenge: patient data is scattered across dozens of different IoT devices - glucose monitors, heart rate sensors, wearables - each with their own formats and APIs."

**[Scene: Show frustrated doctor looking at multiple screens]**

"This fragmentation leads to missed insights, delayed interventions, and ultimately, worse patient outcomes."

"MediSync solves this by creating a unified, real-time data pipeline using Fivetran's Connector SDK."

---

### [0:30-2:00] Live Demo

**[Scene: Terminal showing project structure]**

"Let me show you MediSync in action."

```bash
# Show project structure
ls -la src/
```

"We've built custom adapters for multiple data sources including Terra API for wearables and MQTT for real-time IoT streaming."

**[Scene: Run dataset streaming demo]**

```bash
python scripts/test_dataset_streaming.py
# Select option 2 (fast playback)
```

"Here we're ingesting real-time health data from multiple patients. Notice how MediSync automatically validates each metric and detects critical values."

**[Scene: Show critical alert]**

"When a critical value is detected - like this dangerously low glucose reading - MediSync immediately flags it for intervention."

**[Scene: Run AI demo]**

```bash
python scripts/demo_ai.py
```

"But MediSync goes beyond simple threshold alerts. Using machine learning, we detect anomalies based on each patient's baseline."

**[Scene: Show AI detecting pattern]**

"Watch as our AI detects a developing health crisis - glucose levels rising, heart rate increasing, oxygen dropping. The system recognizes this pattern and generates predictive risk scores."

**[Scene: Show BigQuery integration]**

"All this data flows seamlessly into Google BigQuery, where healthcare teams can run analytics, create dashboards, and integrate with existing systems."

**[Scene: Show Fivetran connector code]**

```python
# Show src/connector_simple.py
```

"The magic happens through Fivetran's Connector SDK, which handles state management, incremental syncs, and error recovery automatically."

---

### [2:00-2:30] Technical Innovation & Impact

**[Scene: Architecture diagram]**

"MediSync's architecture combines several cutting-edge technologies:"

- "Fivetran SDK for reliable data pipelines"
- "Google BigQuery for scalable analytics" 
- "Real-time streaming with MQTT"
- "Statistical anomaly detection with adaptive baselines"
- "Support for 50+ wearable devices through Terra API"

**[Scene: Show test results]**

```bash
./scripts/run_all_tests.sh
```

"We've built this with production quality in mind - comprehensive testing, proper error handling, and healthcare compliance considerations."

---

### [2:30-3:00] Impact & Conclusion

**[Scene: Show potential impact stats]**

"MediSync has the potential to:"
- "Serve over 1 million patients"
- "Reduce data integration time by 90%"
- "Enable 50% faster response to critical events"
- "Save hospitals $100K+ annually in integration costs"

**[Scene: GitHub repository]**

"The entire project is open source on GitHub. With MediSync, we're not just moving data - we're saving lives through better, faster healthcare insights."

**[Scene: MediSync logo with tagline]**

"MediSync: Unified Health Data. Immediate Insights. Better Outcomes."

"Thank you for watching!"

---

## 📹 Recording Tips

1. **Audio**: Use a good microphone, record in quiet room
2. **Screen**: 1920x1080 minimum, hide desktop icons
3. **Pacing**: Speak clearly, not too fast
4. **Energy**: Be enthusiastic about the impact!
5. **Editing**: Use OBS Studio or Loom
6. **Length**: Must be under 3 minutes

## 🎯 Key Points to Emphasize

- ✅ Solves real healthcare problem
- ✅ Uses Fivetran SDK properly
- ✅ Integrates with Google Cloud
- ✅ Shows live data flowing
- ✅ Demonstrates AI capabilities
- ✅ Production-ready code
- ✅ Open source contribution