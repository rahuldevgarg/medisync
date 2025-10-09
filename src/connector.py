"""Main MediSync Fivetran connector implementation."""

import asyncio
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import structlog

from fivetran_connector_sdk import Connector
from fivetran_connector_sdk import Operations as op
from fivetran_connector_sdk import Logging as log

from .config import config
from .models import HealthMetric, PatientProfile, Alert
from .adapters import TerraAdapter
from .validators import HealthDataValidator


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


def schema(configuration: dict) -> dict:
    """Define the schema for MediSync health data.
    
    Args:
        configuration: Connector configuration
        
    Returns:
        Schema dictionary for Fivetran
    """
    return {
        "health_metrics": {
            "id": "STRING",
            "patient_id": "STRING", 
            "timestamp": "UTC_DATETIME",
            "metric_type": "STRING",
            "value": "DECIMAL",
            "unit": "STRING",
            "device_id": "STRING",
            "confidence": "DECIMAL",
            "metadata": "JSON",
            "_fivetran_synced": "UTC_DATETIME"
        },
        "patient_profiles": {
            "patient_id": "STRING",
            "age": "INTEGER",
            "gender": "STRING", 
            "conditions": "JSON",
            "risk_scores": "JSON",
            "created_at": "UTC_DATETIME",
            "updated_at": "UTC_DATETIME",
            "_fivetran_synced": "UTC_DATETIME"
        },
        "alerts": {
            "alert_id": "STRING",
            "patient_id": "STRING",
            "alert_type": "STRING",
            "severity": "STRING",
            "message": "STRING",
            "triggered_at": "UTC_DATETIME",
            "resolved_at": "UTC_DATETIME",
            "metadata": "JSON",
            "_fivetran_synced": "UTC_DATETIME"
        }
    }


def update(configuration: dict, state: dict):
    """Sync health data from various IoT sources.
    
    Args:
        configuration: Connector configuration
        state: Current sync state
        
    Yields:
        Operations for Fivetran
        
    Returns:
        Updated state
    """
    logger.info("medisync_update_started", state=state)
    
    # Initialize components
    validator = HealthDataValidator(strict=False)
    adapters = []
    
    # Initialize Terra adapter if configured
    if config.terra_api_key and config.terra_dev_id:
        try:
            terra_adapter = TerraAdapter(
                api_key=config.terra_api_key,
                dev_id=config.terra_dev_id
            )
            if await terra_adapter.test_connection():
                adapters.append(terra_adapter)
                logger.info("terra_adapter_initialized")
            else:
                logger.error("terra_connection_test_failed")
        except Exception as e:
            logger.error("terra_adapter_init_failed", error=str(e))
    
    # Process each adapter
    new_state = state.copy()
    total_records = 0
    
    for adapter in adapters:
        source_name = adapter.get_source_name()
        adapter_state = state.get(source_name, {})
        
        try:
            logger.info(f"{source_name}_sync_started")
            
            # Fetch data from adapter
            async for metric in adapter.fetch_data(adapter_state):
                # Validate metric
                if validator.validate_metric(metric):
                    # Generate unique ID
                    metric_id = f"{metric.patient_id}_{metric.timestamp.isoformat()}_{metric.metric_type.value}"
                    
                    # Convert to dict and add ID
                    metric_dict = metric.to_dict()
                    metric_dict["id"] = metric_id
                    
                    # Upsert to Fivetran
                    yield op.upsert("health_metrics", metric_dict)
                    total_records += 1
                    
                    # Check for alerts
                    if metric.is_critical():
                        alert = Alert(
                            alert_id=f"alert_{metric_id}",
                            patient_id=metric.patient_id,
                            alert_type="critical_metric",
                            severity="high",
                            message=f"Critical {metric.metric_type.value}: {metric.value} {metric.unit}",
                            triggered_at=datetime.utcnow(),
                            metadata={
                                "metric_type": metric.metric_type.value,
                                "value": metric.value,
                                "threshold": "critical"
                            }
                        )
                        yield op.upsert("alerts", alert.to_dict())
            
            # Update adapter state
            new_adapter_state = await adapter.fetch_data(adapter_state).__anext__()
            new_state[source_name] = new_adapter_state
            
            logger.info(f"{source_name}_sync_completed", 
                records_synced=total_records,
                validation_stats=validator.get_stats()
            )
            
        except Exception as e:
            logger.error(f"{source_name}_sync_failed", error=str(e))
            # Continue with other adapters
            continue
    
    # Log final stats
    logger.info("medisync_update_completed",
        total_records=total_records,
        sources_synced=len(adapters),
        validation_stats=validator.get_stats()
    )
    
    return new_state


# Create the Fivetran connector
@Connector
class MediSyncConnector:
    """MediSync Healthcare IoT Data Connector."""
    
    schema = staticmethod(schema)
    update = staticmethod(update)


# For local testing
if __name__ == "__main__":
    # Validate configuration
    if not config.validate():
        logger.error("Configuration validation failed")
        exit(1)
        
    logger.info("MediSync connector ready", 
        sources={
            "terra": bool(config.terra_api_key),
            "igm": bool(config.igm_api_key),
            "mqtt": bool(config.mqtt_broker)
        }
    )
    
    # Run test sync
    test_state = {}
    test_config = {}
    
    print("Running test sync...")
    asyncio.run(update(test_config, test_state))