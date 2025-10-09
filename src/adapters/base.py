"""Base adapter interface for health data sources."""

from abc import ABC, abstractmethod
from typing import Dict, Generator, Any, Optional
from datetime import datetime
import structlog

from ..models import HealthMetric


logger = structlog.get_logger(__name__)


class HealthDataAdapter(ABC):
    """Abstract base class for health data adapters."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize adapter with configuration.
        
        Args:
            config: Adapter-specific configuration
        """
        self.config = config
        self._validate_config()
        
    @abstractmethod
    def _validate_config(self) -> None:
        """Validate adapter configuration.
        
        Raises:
            ValueError: If configuration is invalid
        """
        pass
    
    @abstractmethod
    async def fetch_data(
        self, 
        state: Dict[str, Any],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Generator[HealthMetric, None, Dict[str, Any]]:
        """Fetch health data from source.
        
        Args:
            state: Current sync state
            start_date: Optional start date for data fetch
            end_date: Optional end date for data fetch
            
        Yields:
            HealthMetric objects
            
        Returns:
            Updated state dictionary
        """
        pass
    
    @abstractmethod
    def get_source_name(self) -> str:
        """Get the name of this data source."""
        pass
    
    async def test_connection(self) -> bool:
        """Test connection to data source.
        
        Returns:
            True if connection successful
        """
        try:
            logger.info(f"testing_connection", source=self.get_source_name())
            # Try to fetch minimal data
            state = {}
            async for _ in self.fetch_data(state):
                # Got at least one record, connection works
                logger.info("connection_test_successful", source=self.get_source_name())
                return True
            # No data but no errors - still counts as success
            logger.info("connection_test_successful_no_data", source=self.get_source_name())
            return True
        except Exception as e:
            logger.error("connection_test_failed", 
                source=self.get_source_name(),
                error=str(e)
            )
            return False
    
    def normalize_timestamp(self, timestamp: Any) -> datetime:
        """Normalize various timestamp formats to datetime.
        
        Args:
            timestamp: Timestamp in various formats
            
        Returns:
            Normalized datetime object
        """
        if isinstance(timestamp, datetime):
            return timestamp
        elif isinstance(timestamp, str):
            # Try common formats
            formats = [
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d"
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(timestamp, fmt)
                except ValueError:
                    continue
            # If all fail, try ISO format
            return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        elif isinstance(timestamp, (int, float)):
            # Assume Unix timestamp
            return datetime.fromtimestamp(timestamp)
        else:
            raise ValueError(f"Unsupported timestamp format: {type(timestamp)}")