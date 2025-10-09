"""Terra API adapter for wearable device data."""

from typing import Dict, Generator, Any, Optional, List
from datetime import datetime, timedelta
import asyncio
import httpx
import structlog

from .base import HealthDataAdapter
from ..models import HealthMetric, MetricType


logger = structlog.get_logger(__name__)


class TerraAdapter(HealthDataAdapter):
    """Adapter for Terra API wearable data."""
    
    BASE_URL = "https://api.tryterra.co/v2"
    
    # Map Terra data types to our metric types
    METRIC_MAPPING = {
        "glucose": MetricType.GLUCOSE,
        "heart_rate": MetricType.HEART_RATE,
        "blood_oxygen": MetricType.OXYGEN_SATURATION,
        "body_temperature": MetricType.TEMPERATURE,
        "active_calories": MetricType.CALORIES_BURNED,
        "steps": MetricType.STEPS,
        "sleep_duration_awake_state": MetricType.SLEEP_DURATION
    }
    
    def __init__(self, api_key: str, dev_id: str):
        """Initialize Terra adapter.
        
        Args:
            api_key: Terra API key
            dev_id: Terra developer ID
        """
        config = {"api_key": api_key, "dev_id": dev_id}
        super().__init__(config)
        
        self.headers = {
            "X-API-Key": api_key,
            "dev-id": dev_id,
            "Content-Type": "application/json"
        }
        
    def _validate_config(self) -> None:
        """Validate Terra configuration."""
        if not self.config.get("api_key"):
            raise ValueError("Terra API key is required")
        if not self.config.get("dev_id"):
            raise ValueError("Terra developer ID is required")
            
    def get_source_name(self) -> str:
        """Get source name."""
        return "terra"
    
    async def fetch_data(
        self,
        state: Dict[str, Any],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Generator[HealthMetric, None, Dict[str, Any]]:
        """Fetch health data from Terra API.
        
        Args:
            state: Current sync state with last_sync_timestamp
            start_date: Start date for data fetch
            end_date: End date for data fetch
            
        Yields:
            HealthMetric objects
            
        Returns:
            Updated state with new last_sync_timestamp
        """
        # Determine date range
        if not start_date:
            last_sync = state.get("last_sync_timestamp")
            if last_sync:
                start_date = datetime.fromisoformat(last_sync)
            else:
                # Default to last 7 days for initial sync
                start_date = datetime.utcnow() - timedelta(days=7)
                
        if not end_date:
            end_date = datetime.utcnow()
            
        logger.info("terra_sync_started", 
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat()
        )
        
        async with httpx.AsyncClient() as client:
            # Get list of connected users
            users = await self._get_users(client)
            
            for user in users:
                # Fetch data for each user
                try:
                    # Get daily summaries
                    daily_data = await self._get_daily_data(
                        client, user["user_id"], start_date, end_date
                    )
                    
                    for day_data in daily_data:
                        # Convert Terra data to HealthMetrics
                        for metric in self._parse_daily_data(user["user_id"], day_data):
                            yield metric
                            
                    # Get glucose data if available
                    glucose_data = await self._get_glucose_data(
                        client, user["user_id"], start_date, end_date
                    )
                    
                    for glucose_reading in glucose_data:
                        for metric in self._parse_glucose_data(user["user_id"], glucose_reading):
                            yield metric
                            
                except Exception as e:
                    logger.error("terra_user_fetch_failed",
                        user_id=user["user_id"],
                        error=str(e)
                    )
                    continue
                    
        # Update state - store in instance variable for caller to retrieve
        self._last_state = state.copy()
        self._last_state["last_sync_timestamp"] = end_date.isoformat()
    
    async def _get_users(self, client: httpx.AsyncClient) -> List[Dict[str, Any]]:
        """Get list of connected Terra users."""
        response = await client.get(
            f"{self.BASE_URL}/users",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json().get("users", [])
    
    async def _get_daily_data(
        self,
        client: httpx.AsyncClient,
        user_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get daily summary data for a user."""
        response = await client.get(
            f"{self.BASE_URL}/daily",
            headers=self.headers,
            params={
                "user_id": user_id,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "to_webhook": "false"
            }
        )
        response.raise_for_status()
        return response.json().get("data", [])
    
    async def _get_glucose_data(
        self,
        client: httpx.AsyncClient,
        user_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get glucose data for a user."""
        response = await client.get(
            f"{self.BASE_URL}/glucose",
            headers=self.headers,
            params={
                "user_id": user_id,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "to_webhook": "false"
            }
        )
        response.raise_for_status()
        return response.json().get("data", [])
    
    def _parse_daily_data(
        self, 
        patient_id: str, 
        day_data: Dict[str, Any]
    ) -> Generator[HealthMetric, None, None]:
        """Parse daily summary data into HealthMetrics."""
        metadata = day_data.get("metadata", {})
        
        # Heart rate data
        if "heart_rate_data" in day_data:
            hr_data = day_data["heart_rate_data"]
            if "summary" in hr_data and "avg_hr_bpm" in hr_data["summary"]:
                yield HealthMetric(
                    patient_id=patient_id,
                    timestamp=self.normalize_timestamp(metadata.get("start_time")),
                    metric_type=MetricType.HEART_RATE,
                    value=float(hr_data["summary"]["avg_hr_bpm"]),
                    unit="bpm",
                    device_id=self._get_device_id(metadata),
                    metadata={
                        "source": "terra",
                        "provider": metadata.get("provider"),
                        "min_hr": hr_data["summary"].get("min_hr_bpm"),
                        "max_hr": hr_data["summary"].get("max_hr_bpm")
                    }
                )
                
        # Oxygen saturation data
        if "oxygen_data" in day_data:
            o2_data = day_data["oxygen_data"]
            if "saturation_samples" in o2_data:
                for sample in o2_data["saturation_samples"]:
                    yield HealthMetric(
                        patient_id=patient_id,
                        timestamp=self.normalize_timestamp(sample.get("timestamp")),
                        metric_type=MetricType.OXYGEN_SATURATION,
                        value=float(sample.get("percentage", 0)),
                        unit="%",
                        device_id=self._get_device_id(metadata),
                        metadata={
                            "source": "terra",
                            "provider": metadata.get("provider")
                        }
                    )
                    
        # Steps data
        if "distance_data" in day_data:
            dist_data = day_data["distance_data"]
            if "summary" in dist_data and "steps" in dist_data["summary"]:
                yield HealthMetric(
                    patient_id=patient_id,
                    timestamp=self.normalize_timestamp(metadata.get("start_time")),
                    metric_type=MetricType.STEPS,
                    value=float(dist_data["summary"]["steps"]),
                    unit="steps",
                    device_id=self._get_device_id(metadata),
                    metadata={
                        "source": "terra",
                        "provider": metadata.get("provider"),
                        "distance_meters": dist_data["summary"].get("distance_meters")
                    }
                )
    
    def _parse_glucose_data(
        self,
        patient_id: str,
        glucose_data: Dict[str, Any]
    ) -> Generator[HealthMetric, None, None]:
        """Parse glucose data into HealthMetrics."""
        if "blood_glucose_samples" in glucose_data:
            for sample in glucose_data["blood_glucose_samples"]:
                yield HealthMetric(
                    patient_id=patient_id,
                    timestamp=self.normalize_timestamp(sample.get("timestamp")),
                    metric_type=MetricType.GLUCOSE,
                    value=float(sample.get("glucose_mg_per_dL", 0)),
                    unit="mg/dL",
                    device_id=self._get_device_id(sample),
                    metadata={
                        "source": "terra",
                        "sample_type": sample.get("type"),
                        "flag": sample.get("flag")
                    }
                )
    
    def _get_device_id(self, metadata: Dict[str, Any]) -> str:
        """Extract device ID from metadata."""
        provider = metadata.get("provider", "unknown")
        device_model = metadata.get("device_model", "")
        return f"{provider}_{device_model}" if device_model else provider