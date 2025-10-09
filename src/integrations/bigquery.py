"""BigQuery integration for MediSync."""

from typing import Dict, List, Any, Optional
import os
import structlog

logger = structlog.get_logger(__name__)

# Try to import Google Cloud BigQuery
try:
    from google.cloud import bigquery
    from google.cloud.exceptions import NotFound
    BIGQUERY_AVAILABLE = True
except ImportError:
    BIGQUERY_AVAILABLE = False
    logger.warning("google-cloud-bigquery not available, using mock")


class BigQueryClient:
    """BigQuery client for storing health data."""
    
    def __init__(self, project: str, dataset: str):
        """Initialize BigQuery client.
        
        Args:
            project: GCP project ID
            dataset: BigQuery dataset name
        """
        self.project = project
        self.dataset = dataset
        self.dataset_id = f"{project}.{dataset}"
        
        if BIGQUERY_AVAILABLE and os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            self.client = bigquery.Client(project=project)
            self.available = True
        else:
            self.client = None
            self.available = False
            logger.warning("BigQuery not available, using mock mode")
    
    def create_dataset_if_not_exists(self) -> None:
        """Create dataset if it doesn't exist."""
        if not self.available:
            return
            
        dataset = bigquery.Dataset(self.dataset_id)
        dataset.location = "US"
        
        try:
            dataset = self.client.create_dataset(dataset, exists_ok=True)
            logger.info("dataset_created", dataset=self.dataset_id)
        except Exception as e:
            logger.error("dataset_creation_failed", error=str(e))
            raise
    
    def create_table_if_not_exists(self, table_name: str, schema_dict: Dict[str, str]) -> None:
        """Create table with schema if it doesn't exist.
        
        Args:
            table_name: Name of the table
            schema_dict: Dictionary mapping field names to BigQuery types
        """
        if not self.available:
            return
            
        table_id = f"{self.dataset_id}.{table_name}"
        
        # Convert schema dict to BigQuery schema
        schema = []
        for field_name, field_type in schema_dict.items():
            if field_name.startswith("_"):  # Skip internal fields
                continue
            schema.append(bigquery.SchemaField(field_name, field_type))
        
        table = bigquery.Table(table_id, schema=schema)
        
        try:
            table = self.client.create_table(table, exists_ok=True)
            logger.info("table_created", table=table_id)
        except Exception as e:
            logger.error("table_creation_failed", table=table_id, error=str(e))
            raise
    
    def insert_rows(self, table_name: str, rows: List[Dict[str, Any]]) -> None:
        """Insert rows into BigQuery table.
        
        Args:
            table_name: Target table name
            rows: List of row dictionaries to insert
        """
        if not self.available:
            return
            
        table_id = f"{self.dataset_id}.{table_name}"
        table = self.client.get_table(table_id)
        
        errors = self.client.insert_rows_json(table, rows)
        
        if errors:
            logger.error("row_insertion_failed", 
                table=table_id,
                errors=errors
            )
            raise RuntimeError(f"Failed to insert rows: {errors}")
        else:
            logger.info("rows_inserted",
                table=table_id,
                count=len(rows)
            )
    
    def query(self, sql: str) -> List[Dict[str, Any]]:
        """Execute a query and return results.
        
        Args:
            sql: SQL query string
            
        Returns:
            List of result rows as dictionaries
        """
        if not self.available:
            return []
            
        query_job = self.client.query(sql)
        results = query_job.result()
        
        return [dict(row) for row in results]
    
    def setup_schema(self) -> None:
        """Set up all required tables with schemas."""
        from ..connector import schema as fivetran_schema
        
        # Create dataset
        self.create_dataset_if_not_exists()
        
        # Create tables from Fivetran schema
        schemas = fivetran_schema({})
        
        # Map Fivetran types to BigQuery types
        type_mapping = {
            "STRING": "STRING",
            "INTEGER": "INT64",
            "DECIMAL": "NUMERIC",
            "UTC_DATETIME": "TIMESTAMP",
            "JSON": "JSON"
        }
        
        for table_name, table_schema in schemas.items():
            bq_schema = {}
            for field_name, field_type in table_schema.items():
                bq_type = type_mapping.get(field_type, "STRING")
                bq_schema[field_name] = bq_type
            
            self.create_table_if_not_exists(table_name, bq_schema)