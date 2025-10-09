"""MQTT adapter for real-time healthcare IoT data."""

import json
import asyncio
from typing import Dict, Generator, Any, Optional, List, Callable
from datetime import datetime
import paho.mqtt.client as mqtt
import structlog

from .base import HealthDataAdapter
from ..models import HealthMetric, MetricType

logger = structlog.get_logger(__name__)


class MQTTAdapter(HealthDataAdapter):
    """Adapter for MQTT-based healthcare IoT devices."""
    
    TOPIC_PATTERNS = [
        "health/+/glucose",
        "health/+/heartrate", 
        "health/+/bloodpressure",
        "health/+/temperature",
        "health/+/spo2"
    ]
    
    def __init__(
        self,
        broker: str,
        port: int = 1883,
        username: Optional[str] = None,
        password: Optional[str] = None,
        topics: Optional[List[str]] = None
    ):
        """Initialize MQTT adapter.
        
        Args:
            broker: MQTT broker address
            port: MQTT broker port
            username: Optional username for authentication
            password: Optional password for authentication
            topics: List of topics to subscribe to
        """
        config = {
            "broker": broker,
            "port": port,
            "username": username,
            "password": password,
            "topics": topics or self.TOPIC_PATTERNS
        }
        super().__init__(config)
        
        self.client = mqtt.Client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        
        # Queue for received messages
        self._message_queue = asyncio.Queue()
        self._connected = False
        
    def _validate_config(self) -> None:
        """Validate MQTT configuration."""
        if not self.config.get("broker"):
            raise ValueError("MQTT broker address is required")
            
    def get_source_name(self) -> str:
        """Get source name."""
        return "mqtt"
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback for MQTT connection."""
        if rc == 0:
            logger.info("mqtt_connected", broker=self.config["broker"])
            self._connected = True
            
            # Subscribe to topics
            for topic in self.config["topics"]:
                client.subscribe(topic)
                logger.info("mqtt_subscribed", topic=topic)
        else:
            logger.error("mqtt_connection_failed", rc=rc)
            
    def _on_disconnect(self, client, userdata, rc):
        """Callback for MQTT disconnection."""
        self._connected = False
        logger.warning("mqtt_disconnected", rc=rc)
        
    def _on_message(self, client, userdata, msg):
        """Callback for MQTT messages."""
        try:
            # Parse message
            topic_parts = msg.topic.split('/')
            if len(topic_parts) >= 3:
                device_id = topic_parts[1]
                metric_type = topic_parts[2]
                
                # Decode payload
                payload = json.loads(msg.payload.decode('utf-8'))
                
                # Add to queue
                asyncio.create_task(self._message_queue.put({
                    "device_id": device_id,
                    "metric_type": metric_type,
                    "payload": payload,
                    "timestamp": datetime.now()
                }))
                
        except Exception as e:
            logger.error("mqtt_message_parse_error", 
                topic=msg.topic,
                error=str(e)
            )
    
    async def connect(self) -> None:
        """Connect to MQTT broker."""
        if self.config.get("username") and self.config.get("password"):
            self.client.username_pw_set(
                self.config["username"],
                self.config["password"]
            )
            
        self.client.connect(
            self.config["broker"],
            self.config["port"],
            60
        )
        
        # Start client loop in background
        self.client.loop_start()
        
        # Wait for connection
        for _ in range(10):
            if self._connected:
                return
            await asyncio.sleep(0.5)
            
        raise ConnectionError("Failed to connect to MQTT broker")
    
    async def disconnect(self) -> None:
        """Disconnect from MQTT broker."""
        self.client.loop_stop()
        self.client.disconnect()
        self._connected = False
    
    async def fetch_data(
        self,
        state: Dict[str, Any],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Generator[HealthMetric, None, Dict[str, Any]]:
        """Fetch real-time health data from MQTT.
        
        Args:
            state: Current sync state
            start_date: Not used for real-time data
            end_date: Not used for real-time data
            
        Yields:
            HealthMetric objects as they arrive
            
        Returns:
            Updated state
        """
        # Connect if not connected
        if not self._connected:
            await self.connect()
            
        # Process messages from queue
        processed = 0
        timeout = 30  # seconds
        
        try:
            while True:
                try:
                    # Get message with timeout
                    msg = await asyncio.wait_for(
                        self._message_queue.get(),
                        timeout=timeout
                    )
                    
                    # Convert to HealthMetric
                    metric = self._parse_message(msg)
                    if metric:
                        yield metric
                        processed += 1
                        
                except asyncio.TimeoutError:
                    # No more messages
                    break
                    
        except Exception as e:
            logger.error("mqtt_fetch_error", error=str(e))
            
        logger.info("mqtt_sync_completed", messages_processed=processed)
        
        # Update state - store in instance variable for caller to retrieve
        self._last_state = state.copy()
        self._last_state["last_sync_timestamp"] = datetime.now().isoformat()
        self._last_state["messages_processed"] = processed
    
    def _parse_message(self, msg: Dict[str, Any]) -> Optional[HealthMetric]:
        """Parse MQTT message into HealthMetric.
        
        Args:
            msg: Message dictionary
            
        Returns:
            HealthMetric or None if parsing fails
        """
        try:
            device_id = msg["device_id"]
            metric_type_str = msg["metric_type"]
            payload = msg["payload"]
            
            # Map MQTT metric types to our MetricType enum
            type_mapping = {
                "glucose": MetricType.GLUCOSE,
                "heartrate": MetricType.HEART_RATE,
                "bloodpressure": MetricType.BLOOD_PRESSURE_SYSTOLIC,
                "temperature": MetricType.TEMPERATURE,
                "spo2": MetricType.OXYGEN_SATURATION
            }
            
            metric_type = type_mapping.get(metric_type_str)
            if not metric_type:
                logger.warning("unknown_metric_type", type=metric_type_str)
                return None
                
            # Extract value and unit
            value = float(payload.get("value", 0))
            unit = payload.get("unit", "")
            patient_id = payload.get("patient_id", device_id)
            
            # Handle blood pressure special case
            if metric_type_str == "bloodpressure" and "systolic" in payload:
                # Create two metrics for blood pressure
                systolic = HealthMetric(
                    patient_id=patient_id,
                    timestamp=msg["timestamp"],
                    metric_type=MetricType.BLOOD_PRESSURE_SYSTOLIC,
                    value=float(payload["systolic"]),
                    unit="mmHg",
                    device_id=device_id,
                    metadata={"source": "mqtt"}
                )
                return systolic
                
            return HealthMetric(
                patient_id=patient_id,
                timestamp=msg["timestamp"],
                metric_type=metric_type,
                value=value,
                unit=unit,
                device_id=device_id,
                confidence=payload.get("confidence", 1.0),
                metadata={
                    "source": "mqtt",
                    "raw_payload": payload
                }
            )
            
        except Exception as e:
            logger.error("message_parse_error", error=str(e), msg=msg)
            return None