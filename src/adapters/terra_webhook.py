#!/usr/bin/env python3
"""Terra Webhook receiver for real-time wearable data."""

from flask import Flask, request, jsonify
import logging
import json
from datetime import datetime
from typing import Dict, Any, List
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import HealthMetric, MetricType

app = Flask(__name__)
logger = logging.getLogger(__name__)

# Terra metric type mapping
TERRA_METRIC_MAP = {
    "heart_rate_data": MetricType.HEART_RATE,
    "blood_glucose_data": MetricType.GLUCOSE,
    "blood_pressure_data": MetricType.BLOOD_PRESSURE_SYSTOLIC,
    "oxygen_data": MetricType.OXYGEN_SATURATION,
    "temperature_data": MetricType.TEMPERATURE,
    "daily_data.steps": MetricType.STEPS
}

def parse_terra_webhook(data: Dict[str, Any]) -> List[HealthMetric]:
    """Parse Terra webhook data into HealthMetric objects."""
    metrics = []
    
    # Extract user info
    user = data.get("user", {})
    patient_id = user.get("user_id", "UNKNOWN")
    
    # Process each data type
    for data_type, metric_type in TERRA_METRIC_MAP.items():
        if "." in data_type:  # Handle nested data like daily_data.steps
            parts = data_type.split(".")
            nested_data = data
            for part in parts[:-1]:
                nested_data = nested_data.get(part, {})
            values = nested_data.get(parts[-1], [])
        else:
            values = data.get(data_type, [])
        
        # Convert each value to HealthMetric
        if isinstance(values, list):
            for entry in values:
                if isinstance(entry, dict):
                    value = entry.get("value") or entry.get("avg") or entry.get("samples", [{}])[0].get("value")
                    timestamp_str = entry.get("timestamp") or entry.get("start_time")
                    
                    if value and timestamp_str:
                        try:
                            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                            
                            # Determine unit based on metric type
                            unit = {
                                MetricType.HEART_RATE: "bpm",
                                MetricType.GLUCOSE: "mg/dL",
                                MetricType.BLOOD_PRESSURE_SYSTOLIC: "mmHg",
                                MetricType.OXYGEN_SATURATION: "%",
                                MetricType.TEMPERATURE: "°C",
                                MetricType.STEPS: "steps"
                            }.get(metric_type, "units")
                            
                            metric = HealthMetric(
                                patient_id=patient_id,
                                timestamp=timestamp,
                                metric_type=metric_type,
                                value=float(value),
                                unit=unit,
                                device_id=user.get("provider", "terra"),
                                metadata={
                                    "source": "terra_webhook",
                                    "provider": user.get("provider"),
                                    "reference_id": user.get("reference_id")
                                }
                            )
                            metrics.append(metric)
                        except Exception as e:
                            logger.error(f"Error parsing metric: {e}")
    
    return metrics

@app.route('/terra/webhook', methods=['POST'])
def terra_webhook():
    """Receive Terra webhook data."""
    try:
        # Log incoming data
        data = request.get_json()
        logger.info(f"Received Terra webhook: {json.dumps(data, indent=2)}")
        
        # Verify webhook signature (if provided)
        signature = request.headers.get('Terra-Signature')
        if signature:
            # TODO: Implement signature verification
            pass
        
        # Parse health metrics
        metrics = parse_terra_webhook(data)
        
        # Process metrics (in production, send to BigQuery)
        for metric in metrics:
            logger.info(f"Processed metric: {metric}")
            # Here you would send to your data pipeline
        
        return jsonify({
            "status": "success",
            "metrics_processed": len(metrics)
        }), 200
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy"}), 200

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host='0.0.0.0', port=8080, debug=True)