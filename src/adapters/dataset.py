#!/usr/bin/env python3
"""Dataset adapter for loading free health data."""

import json
import asyncio
from datetime import datetime, timedelta
from typing import AsyncIterator, Dict, Any, Optional, List
import random
import os
import structlog

from ..models import HealthMetric, MetricType
from .base import HealthDataAdapter

class DatasetAdapter(HealthDataAdapter):
    """Adapter for loading health data from free datasets."""
    
    def __init__(self, dataset_path: str = "data/datasets/combined_health_data.json", config: Dict[str, Any] = None):
        """Initialize dataset adapter."""
        self.dataset_path = dataset_path
        self.data = []
        self.current_index = 0
        self.real_time_mode = False
        self.speed_multiplier = 60  # 60x speed by default
        self.logger = structlog.get_logger(__name__)
        
        config = config or {"dataset_path": dataset_path}
        super().__init__(config)
        
    def get_source_name(self) -> str:
        """Return the data source name."""
        return "public_datasets"
        
    def _validate_config(self) -> None:
        """Validate configuration - dataset path must exist."""
        if not self.dataset_path:
            raise ValueError("Dataset path must be specified")
        
    async def connect(self) -> None:
        """Load dataset into memory."""
        if not os.path.exists(self.dataset_path):
            raise FileNotFoundError(f"Dataset not found: {self.dataset_path}")
        
        with open(self.dataset_path, 'r') as f:
            raw_data = json.load(f)
        
        # Convert to HealthMetric objects
        for item in raw_data:
            # Parse timestamp
            if isinstance(item['timestamp'], str):
                timestamp = datetime.fromisoformat(item['timestamp'].replace('Z', '+00:00'))
            else:
                timestamp = datetime.fromtimestamp(item['timestamp'])
            
            # Map metric type
            metric_type = MetricType(item['metric_type'])
            
            metric = HealthMetric(
                patient_id=item['patient_id'],
                timestamp=timestamp,
                metric_type=metric_type,
                value=float(item['value']),
                unit=item['unit'],
                device_id=item.get('device_id', 'Unknown'),
                confidence=item.get('confidence'),
                metadata=item.get('metadata', {})
            )
            self.data.append(metric)
        
        # Sort by timestamp
        self.data.sort(key=lambda m: m.timestamp)
        self.logger.info(f"Loaded {len(self.data)} health metrics from dataset")
        
    async def disconnect(self) -> None:
        """Clean up resources."""
        self.data = []
        self.current_index = 0
        
    async def fetch_data(self, state: Dict[str, Any]) -> AsyncIterator[HealthMetric]:
        """Fetch health metrics from dataset."""
        if not self.data:
            await self.connect()
        
        # Get last sync time from state
        last_sync = state.get('last_sync_time')
        if last_sync:
            if isinstance(last_sync, str):
                last_sync = datetime.fromisoformat(last_sync)
            else:
                last_sync = datetime.fromtimestamp(last_sync)
        
        # Find starting index
        start_index = 0
        if last_sync:
            for i, metric in enumerate(self.data):
                if metric.timestamp > last_sync:
                    start_index = i
                    break
        
        # Yield metrics
        if self.real_time_mode:
            # Simulate real-time streaming
            async for metric in self._stream_realtime(start_index):
                yield metric
        else:
            # Return all data at once
            for metric in self.data[start_index:]:
                yield metric
                
    async def _stream_realtime(self, start_index: int) -> AsyncIterator[HealthMetric]:
        """Stream data in simulated real-time."""
        if start_index >= len(self.data):
            return
        
        # Calculate time offset to current time
        first_metric_time = self.data[start_index].timestamp
        current_time = datetime.now()
        time_offset = current_time - first_metric_time
        
        self.logger.info("Starting real-time simulation...")
        
        for i in range(start_index, len(self.data)):
            metric = self.data[i]
            
            # Calculate when this metric should be sent
            adjusted_time = metric.timestamp + time_offset
            wait_time = (adjusted_time - datetime.now()).total_seconds()
            
            # Apply speed multiplier
            wait_time = wait_time / self.speed_multiplier
            
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            # Update timestamp to current time for realism
            metric.timestamp = datetime.now()
            
            yield metric
            
    def enable_realtime_mode(self, speed: int = 60):
        """Enable real-time streaming mode.
        
        Args:
            speed: Speed multiplier (60 = 1 hour of data per minute)
        """
        self.real_time_mode = True
        self.speed_multiplier = speed
        
    def get_summary(self) -> Dict[str, Any]:
        """Get dataset summary."""
        if not self.data:
            return {"status": "not_loaded"}
        
        patient_ids = set(m.patient_id for m in self.data)
        metric_types = set(m.metric_type.value for m in self.data)
        
        return {
            "total_records": len(self.data),
            "patients": len(patient_ids),
            "metric_types": list(metric_types),
            "date_range": {
                "start": self.data[0].timestamp.isoformat(),
                "end": self.data[-1].timestamp.isoformat()
            },
            "real_time_mode": self.real_time_mode,
            "speed_multiplier": self.speed_multiplier
        }