#!/usr/bin/env python3
"""AI-powered anomaly detection for health metrics."""

import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
import structlog
from collections import defaultdict
from scipy import stats

from ..models import HealthMetric, MetricType, Alert

logger = structlog.get_logger(__name__)


class AnomalyDetector:
    """ML-based anomaly detection for health metrics."""
    
    def __init__(self, sensitivity: float = 2.5):
        """Initialize anomaly detector.
        
        Args:
            sensitivity: Z-score threshold for anomaly detection (default 2.5)
        """
        self.sensitivity = sensitivity
        self.patient_baselines = defaultdict(lambda: defaultdict(list))
        self.models = {}
        
    def update_baseline(self, metric: HealthMetric) -> None:
        """Update patient baseline with new metric.
        
        Args:
            metric: New health metric to incorporate
        """
        key = (metric.patient_id, metric.metric_type)
        self.patient_baselines[key]["values"].append(metric.value)
        self.patient_baselines[key]["timestamps"].append(metric.timestamp)
        
        # Keep only last 30 days of data
        cutoff = datetime.now() - timedelta(days=30)
        values = self.patient_baselines[key]["values"]
        timestamps = self.patient_baselines[key]["timestamps"]
        
        # Filter old data
        filtered = [(v, t) for v, t in zip(values, timestamps) if t > cutoff]
        if filtered:
            self.patient_baselines[key]["values"] = [v for v, _ in filtered]
            self.patient_baselines[key]["timestamps"] = [t for _, t in filtered]
            
    def detect_anomaly(self, metric: HealthMetric) -> Tuple[bool, float, Optional[str]]:
        """Detect if a metric is anomalous using statistical methods.
        
        Args:
            metric: Health metric to analyze
            
        Returns:
            Tuple of (is_anomaly, anomaly_score, reason)
        """
        key = (metric.patient_id, metric.metric_type)
        baseline_data = self.patient_baselines[key]["values"]
        
        # Need at least 10 data points for reliable statistics
        if len(baseline_data) < 10:
            self.update_baseline(metric)
            return False, 0.0, None
            
        # Calculate statistics
        mean = np.mean(baseline_data)
        std = np.std(baseline_data)
        
        if std == 0:  # No variation in historical data
            self.update_baseline(metric)
            return False, 0.0, None
            
        # Calculate z-score
        z_score = abs((metric.value - mean) / std)
        
        # Check for anomaly
        is_anomaly = z_score > self.sensitivity
        
        # Determine reason
        reason = None
        if is_anomaly:
            if metric.value > mean:
                reason = f"Unusually high {metric.metric_type.value} ({metric.value:.1f} vs avg {mean:.1f})"
            else:
                reason = f"Unusually low {metric.metric_type.value} ({metric.value:.1f} vs avg {mean:.1f})"
                
        # Update baseline with new data
        self.update_baseline(metric)
        
        return is_anomaly, z_score, reason
        
    def detect_pattern_anomaly(self, metrics: List[HealthMetric]) -> List[Dict]:
        """Detect anomalous patterns across multiple metrics.
        
        Args:
            metrics: List of health metrics to analyze
            
        Returns:
            List of pattern anomalies detected
        """
        anomalies = []
        
        # Group by patient
        patient_metrics = defaultdict(list)
        for metric in metrics:
            patient_metrics[metric.patient_id].append(metric)
            
        for patient_id, patient_data in patient_metrics.items():
            # Sort by timestamp
            patient_data.sort(key=lambda m: m.timestamp)
            
            # Check for rapid changes
            for i in range(1, len(patient_data)):
                if patient_data[i].metric_type == patient_data[i-1].metric_type:
                    time_diff = (patient_data[i].timestamp - patient_data[i-1].timestamp).total_seconds() / 3600
                    if time_diff < 1:  # Within 1 hour
                        value_change = abs(patient_data[i].value - patient_data[i-1].value)
                        percent_change = value_change / patient_data[i-1].value * 100
                        
                        if percent_change > 20:  # 20% change threshold
                            anomalies.append({
                                "type": "rapid_change",
                                "patient_id": patient_id,
                                "metric_type": patient_data[i].metric_type.value,
                                "severity": "high" if percent_change > 50 else "medium",
                                "message": f"Rapid {percent_change:.1f}% change in {patient_data[i].metric_type.value}",
                                "timestamp": patient_data[i].timestamp
                            })
                            
            # Check for missing vitals
            metric_types = set(m.metric_type for m in patient_data)
            expected_vitals = {MetricType.HEART_RATE, MetricType.OXYGEN_SATURATION}
            missing_vitals = expected_vitals - metric_types
            
            if missing_vitals and len(patient_data) > 0:
                anomalies.append({
                    "type": "missing_vitals",
                    "patient_id": patient_id,
                    "severity": "low",
                    "message": f"Missing vital signs: {', '.join(v.value for v in missing_vitals)}",
                    "timestamp": patient_data[-1].timestamp
                })
                
        return anomalies
        
    def predict_risk(self, patient_id: str) -> Dict[str, float]:
        """Predict health risks for a patient using their historical data.
        
        Args:
            patient_id: Patient identifier
            
        Returns:
            Dictionary of risk scores by condition
        """
        risks = {
            "hypoglycemia": 0.0,
            "hyperglycemia": 0.0,
            "cardiac_event": 0.0,
            "respiratory_distress": 0.0
        }
        
        # Get patient's recent metrics
        glucose_data = self.patient_baselines[(patient_id, MetricType.GLUCOSE)]["values"]
        hr_data = self.patient_baselines[(patient_id, MetricType.HEART_RATE)]["values"]
        o2_data = self.patient_baselines[(patient_id, MetricType.OXYGEN_SATURATION)]["values"]
        
        # Hypoglycemia risk (glucose < 70)
        if glucose_data:
            low_glucose_count = sum(1 for g in glucose_data[-10:] if g < 70)
            risks["hypoglycemia"] = min(low_glucose_count / 10.0 * 100, 100)
            
            # Hyperglycemia risk (glucose > 180)
            high_glucose_count = sum(1 for g in glucose_data[-10:] if g > 180)
            risks["hyperglycemia"] = min(high_glucose_count / 10.0 * 100, 100)
            
        # Cardiac event risk (abnormal heart rate patterns)
        if hr_data and len(hr_data) > 5:
            hr_std = np.std(hr_data[-20:])
            if hr_std > 20:  # High variability
                risks["cardiac_event"] = min(hr_std / 50.0 * 100, 100)
                
        # Respiratory distress risk (low O2)
        if o2_data:
            low_o2_count = sum(1 for o in o2_data[-10:] if o < 92)
            risks["respiratory_distress"] = min(low_o2_count / 10.0 * 100, 100)
            
        return risks
        
    def generate_alerts(self, metric: HealthMetric) -> Optional[Alert]:
        """Generate alerts based on anomaly detection.
        
        Args:
            metric: Health metric to analyze
            
        Returns:
            Alert if anomaly detected, None otherwise
        """
        is_anomaly, score, reason = self.detect_anomaly(metric)
        
        if not is_anomaly:
            return None
            
        # Determine severity based on score and metric type
        if score > 4.0 or metric.is_critical():
            severity = "critical"
        elif score > 3.0:
            severity = "high"
        else:
            severity = "medium"
            
        return Alert(
            patient_id=metric.patient_id,
            timestamp=metric.timestamp,
            alert_type="anomaly_detected",
            severity=severity,
            message=reason or f"Anomalous {metric.metric_type.value} detected",
            metric_data={
                "value": metric.value,
                "unit": metric.unit,
                "z_score": round(score, 2),
                "metric_type": metric.metric_type.value
            },
            recommended_action=self._get_recommendation(metric, severity)
        )
        
    def _get_recommendation(self, metric: HealthMetric, severity: str) -> str:
        """Get recommended action based on metric and severity.
        
        Args:
            metric: Health metric
            severity: Alert severity
            
        Returns:
            Recommended action string
        """
        recommendations = {
            MetricType.GLUCOSE: {
                "critical": "Check blood glucose immediately. Contact healthcare provider.",
                "high": "Monitor glucose levels closely. Consider dietary adjustments.",
                "medium": "Track glucose trends. Schedule routine check-up."
            },
            MetricType.HEART_RATE: {
                "critical": "Seek immediate medical attention for cardiac evaluation.",
                "high": "Rest and monitor heart rate. Contact doctor if persists.",
                "medium": "Monitor for patterns. Discuss with doctor at next visit."
            },
            MetricType.OXYGEN_SATURATION: {
                "critical": "Seek emergency care immediately. Low oxygen levels detected.",
                "high": "Monitor breathing. Use supplemental oxygen if prescribed.",
                "medium": "Check sensor placement. Monitor for respiratory symptoms."
            },
            MetricType.BLOOD_PRESSURE_SYSTOLIC: {
                "critical": "Seek immediate medical care for blood pressure emergency.",
                "high": "Rest and recheck in 30 minutes. Contact doctor if elevated.",
                "medium": "Monitor blood pressure regularly. Review medications."
            }
        }
        
        default_recommendations = {
            "critical": "Seek immediate medical attention.",
            "high": "Contact healthcare provider within 24 hours.",
            "medium": "Monitor closely and schedule follow-up."
        }
        
        return recommendations.get(metric.metric_type, default_recommendations).get(
            severity, default_recommendations[severity]
        )