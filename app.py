#!/usr/bin/env python3
"""Web dashboard for MediSync live demo."""

from flask import Flask, render_template, jsonify, request
import json
import os
from datetime import datetime, timedelta
import asyncio
from threading import Thread
import queue

from src.models import HealthMetric, MetricType
from src.ai import AnomalyDetector
from src.validators import HealthDataValidator
from src.adapters import DatasetAdapter

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'demo-secret-key')

# Global state
metrics_queue = queue.Queue(maxsize=1000)
alerts_queue = queue.Queue(maxsize=100)
detector = AnomalyDetector()
validator = HealthDataValidator()

# Background data streaming
streaming_active = False

def background_streaming():
    """Run data streaming in background."""
    global streaming_active
    
    async def stream():
        adapter = DatasetAdapter()
        await adapter.connect()
        adapter.enable_realtime_mode(speed=60)  # 1 hour per minute
        
        async for metric in adapter.fetch_data({}):
            if not streaming_active:
                break
                
            # Validate
            if validator.validate_metric(metric):
                # Check for anomalies
                alert = detector.generate_alerts(metric)
                
                # Add to queues
                try:
                    metrics_queue.put_nowait(metric.to_dict())
                    if alert:
                        alerts_queue.put_nowait(alert.to_dict())
                except queue.Full:
                    # Remove oldest
                    try:
                        metrics_queue.get_nowait()
                        metrics_queue.put_nowait(metric.to_dict())
                    except:
                        pass
                        
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(stream())

@app.route('/')
def index():
    """Main dashboard."""
    return render_template('dashboard.html')

@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

@app.route('/api/metrics/latest')
def latest_metrics():
    """Get latest metrics."""
    metrics = []
    while not metrics_queue.empty() and len(metrics) < 50:
        try:
            metrics.append(metrics_queue.get_nowait())
        except:
            break
    return jsonify(metrics)

@app.route('/api/alerts/latest')
def latest_alerts():
    """Get latest alerts."""
    alerts = []
    while not alerts_queue.empty() and len(alerts) < 20:
        try:
            alerts.append(alerts_queue.get_nowait())
        except:
            break
    return jsonify(alerts)

@app.route('/api/streaming/<action>')
def control_streaming(action):
    """Control data streaming."""
    global streaming_active
    
    if action == 'start':
        if not streaming_active:
            streaming_active = True
            thread = Thread(target=background_streaming)
            thread.daemon = True
            thread.start()
            return jsonify({"status": "started"})
    elif action == 'stop':
        streaming_active = False
        return jsonify({"status": "stopped"})
    
    return jsonify({"status": "unknown action"})

@app.route('/api/stats')
def stats():
    """Get system statistics."""
    return jsonify({
        "metrics_in_queue": metrics_queue.qsize(),
        "alerts_in_queue": alerts_queue.qsize(),
        "streaming_active": streaming_active,
        "validator_stats": validator.get_stats()
    })

if not os.path.exists('templates'):
    os.makedirs('templates')

# Create a simple dashboard template
dashboard_html = '''<!DOCTYPE html>
<html>
<head>
    <title>MediSync Live Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, sans-serif;
            background: #f5f5f5;
            color: #333;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            text-align: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .container { 
            max-width: 1200px; 
            margin: 2rem auto; 
            padding: 0 1rem;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        .card {
            background: white;
            border-radius: 8px;
            padding: 1.5rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .metric {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.5rem 0;
            border-bottom: 1px solid #eee;
        }
        .metric:last-child { border-bottom: none; }
        .value { font-size: 1.5rem; font-weight: bold; }
        .alert {
            padding: 1rem;
            margin: 0.5rem 0;
            border-radius: 4px;
            border-left: 4px solid;
        }
        .alert.critical {
            background: #fee;
            border-color: #f44;
            color: #a00;
        }
        .alert.high {
            background: #ffeaa7;
            border-color: #fdcb6e;
            color: #d63031;
        }
        .alert.medium {
            background: #fffbdd;
            border-color: #f1c40f;
            color: #856404;
        }
        .btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
        }
        .btn:hover { background: #5a67d8; }
        .btn:disabled { background: #ccc; cursor: not-allowed; }
        .status { 
            display: inline-block;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.875rem;
        }
        .status.active { background: #4ade80; color: white; }
        .status.inactive { background: #ef4444; color: white; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏥 MediSync Live Dashboard</h1>
        <p>Real-time Healthcare IoT Monitoring powered by Fivetran & Google Cloud</p>
    </div>
    
    <div class="container">
        <div style="text-align: center; margin-bottom: 2rem;">
            <button id="startBtn" class="btn" onclick="toggleStreaming()">Start Streaming</button>
            <span id="status" class="status inactive" style="margin-left: 1rem;">Inactive</span>
        </div>
        
        <div class="grid">
            <div class="card">
                <h3>📊 Latest Metrics</h3>
                <div id="metrics">
                    <p style="color: #999; text-align: center; padding: 2rem;">
                        No data yet. Click "Start Streaming" to begin.
                    </p>
                </div>
            </div>
            
            <div class="card">
                <h3>🚨 Active Alerts</h3>
                <div id="alerts">
                    <p style="color: #999; text-align: center; padding: 2rem;">
                        No alerts yet.
                    </p>
                </div>
            </div>
            
            <div class="card">
                <h3>📈 System Stats</h3>
                <div id="stats">
                    <div class="metric">
                        <span>Metrics Processed</span>
                        <span class="value" id="metricsCount">0</span>
                    </div>
                    <div class="metric">
                        <span>Alerts Generated</span>
                        <span class="value" id="alertsCount">0</span>
                    </div>
                    <div class="metric">
                        <span>Active Patients</span>
                        <span class="value" id="patientsCount">0</span>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h3>🤖 AI Features</h3>
            <ul style="line-height: 1.8; padding-left: 1.5rem;">
                <li>Real-time anomaly detection with adaptive baselines</li>
                <li>Pattern recognition across multiple vital signs</li>
                <li>Predictive risk scoring for health conditions</li>
                <li>Automated alert generation with clinical recommendations</li>
                <li>Support for 50+ wearable devices via Terra API</li>
            </ul>
        </div>
    </div>
    
    <script>
        let streaming = false;
        let metricsTotal = 0;
        let alertsTotal = 0;
        let patients = new Set();
        
        function toggleStreaming() {
            streaming = !streaming;
            const btn = document.getElementById('startBtn');
            const status = document.getElementById('status');
            
            if (streaming) {
                fetch('/api/streaming/start').then(() => {
                    btn.textContent = 'Stop Streaming';
                    status.textContent = 'Active';
                    status.className = 'status active';
                    pollData();
                });
            } else {
                fetch('/api/streaming/stop').then(() => {
                    btn.textContent = 'Start Streaming';
                    status.textContent = 'Inactive';
                    status.className = 'status inactive';
                });
            }
        }
        
        function pollData() {
            if (!streaming) return;
            
            // Get latest metrics
            fetch('/api/metrics/latest')
                .then(r => r.json())
                .then(metrics => {
                    if (metrics.length > 0) {
                        metricsTotal += metrics.length;
                        updateMetrics(metrics);
                    }
                });
            
            // Get latest alerts
            fetch('/api/alerts/latest')
                .then(r => r.json())
                .then(alerts => {
                    if (alerts.length > 0) {
                        alertsTotal += alerts.length;
                        updateAlerts(alerts);
                    }
                });
            
            // Update stats
            document.getElementById('metricsCount').textContent = metricsTotal;
            document.getElementById('alertsCount').textContent = alertsTotal;
            document.getElementById('patientsCount').textContent = patients.size;
            
            // Poll again
            setTimeout(pollData, 1000);
        }
        
        function updateMetrics(metrics) {
            const container = document.getElementById('metrics');
            const latest = metrics.slice(-5).reverse();
            
            container.innerHTML = latest.map(m => {
                patients.add(m.patient_id);
                const time = new Date(m.timestamp).toLocaleTimeString();
                return `
                    <div class="metric">
                        <span>${m.metric_type} (${m.patient_id.slice(-3)})</span>
                        <span class="value">${m.value.toFixed(1)} ${m.unit}</span>
                    </div>
                    <div style="color: #999; font-size: 0.875rem;">${time}</div>
                `;
            }).join('');
        }
        
        function updateAlerts(alerts) {
            const container = document.getElementById('alerts');
            const latest = alerts.slice(-3).reverse();
            
            container.innerHTML = latest.map(a => `
                <div class="alert ${a.severity}">
                    <strong>${a.severity.toUpperCase()}: ${a.message}</strong>
                    <div style="font-size: 0.875rem; margin-top: 0.5rem;">
                        ${a.recommended_action}
                    </div>
                    <div style="font-size: 0.75rem; color: #666; margin-top: 0.5rem;">
                        Patient: ${a.patient_id}
                    </div>
                </div>
            `).join('');
        }
    </script>
</body>
</html>'''

with open('templates/dashboard.html', 'w') as f:
    f.write(dashboard_html)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)