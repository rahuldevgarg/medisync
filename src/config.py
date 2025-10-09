"""Configuration management for MediSync connector."""

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv
import structlog

# Load environment variables
load_dotenv()

logger = structlog.get_logger(__name__)


@dataclass
class Config:
    """Application configuration."""
    
    # Fivetran
    fivetran_api_key: str
    fivetran_api_secret: str
    
    # Google Cloud
    google_cloud_project: str
    google_cloud_dataset: str
    google_credentials_path: Optional[str]
    
    # API Keys
    terra_api_key: Optional[str]
    terra_dev_id: Optional[str]
    igm_api_key: Optional[str]
    
    # MQTT
    mqtt_broker: str
    mqtt_port: int
    mqtt_username: Optional[str]
    mqtt_password: Optional[str]
    
    # Redis
    redis_url: str
    redis_ttl: int
    
    # Application
    log_level: str
    batch_size: int
    sync_interval_minutes: int
    max_retries: int
    
    # Security
    encryption_key: Optional[str]
    enable_audit_logging: bool
    
    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        return cls(
            # Fivetran
            fivetran_api_key=os.getenv("FIVETRAN_API_KEY", ""),
            fivetran_api_secret=os.getenv("FIVETRAN_API_SECRET", ""),
            
            # Google Cloud
            google_cloud_project=os.getenv("GOOGLE_CLOUD_PROJECT", ""),
            google_cloud_dataset=os.getenv("GOOGLE_CLOUD_DATASET", "health_data"),
            google_credentials_path=os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
            
            # API Keys
            terra_api_key=os.getenv("TERRA_API_KEY"),
            terra_dev_id=os.getenv("TERRA_DEV_ID"),
            igm_api_key=os.getenv("IGM_API_KEY"),
            
            # MQTT
            mqtt_broker=os.getenv("MQTT_BROKER", "localhost"),
            mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
            mqtt_username=os.getenv("MQTT_USERNAME"),
            mqtt_password=os.getenv("MQTT_PASSWORD"),
            
            # Redis
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379"),
            redis_ttl=int(os.getenv("REDIS_TTL", "300")),
            
            # Application
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            batch_size=int(os.getenv("BATCH_SIZE", "1000")),
            sync_interval_minutes=int(os.getenv("SYNC_INTERVAL_MINUTES", "5")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            
            # Security
            encryption_key=os.getenv("ENCRYPTION_KEY"),
            enable_audit_logging=os.getenv("ENABLE_AUDIT_LOGGING", "true").lower() == "true"
        )
    
    def validate(self) -> bool:
        """Validate required configuration."""
        errors = []
        
        # Check required fields
        if not self.google_cloud_project:
            errors.append("GOOGLE_CLOUD_PROJECT is required")
            
        if not self.google_credentials_path or not os.path.exists(self.google_credentials_path):
            errors.append("GOOGLE_APPLICATION_CREDENTIALS must point to valid file")
        
        # Check at least one data source is configured
        if not any([self.terra_api_key, self.igm_api_key, self.mqtt_broker]):
            errors.append("At least one data source must be configured")
            
        if errors:
            for error in errors:
                logger.error("config_validation_error", error=error)
            return False
            
        logger.info("config_validated", sources={
            "terra": bool(self.terra_api_key),
            "igm": bool(self.igm_api_key),
            "mqtt": bool(self.mqtt_broker)
        })
        return True


# Global config instance
config = Config.from_env()