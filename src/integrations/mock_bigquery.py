"""Mock BigQuery client for development and testing."""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class MockBigQueryClient:
    """Mock BigQuery client that simulates Google BigQuery operations."""
    
    def __init__(self, project: str, dataset: str):
        """Initialize mock BigQuery client.
        
        Args:
            project: GCP project ID
            dataset: BigQuery dataset name
        """
        self.project = project
        self.dataset = dataset
        self._tables: Dict[str, List[Dict]] = {
            "health_metrics": [],
            "patient_profiles": [],
            "alerts": []
        }
        
        logger.info("mock_bigquery_initialized", 
            project=project,
            dataset=dataset
        )
    
    def create_dataset_if_not_exists(self) -> None:
        """Simulate dataset creation."""
        logger.info("mock_dataset_created", dataset=self.dataset)
    
    def create_table_if_not_exists(self, table_name: str, schema: Dict[str, str]) -> None:
        """Simulate table creation.
        
        Args:
            table_name: Name of the table
            schema: Table schema definition
        """
        if table_name not in self._tables:
            self._tables[table_name] = []
        
        logger.info("mock_table_created", 
            table=table_name,
            fields=list(schema.keys())
        )
    
    def insert_rows(self, table_name: str, rows: List[Dict[str, Any]]) -> None:
        """Simulate inserting rows into BigQuery.
        
        Args:
            table_name: Target table name
            rows: List of row dictionaries to insert
        """
        if table_name not in self._tables:
            raise ValueError(f"Table {table_name} does not exist")
        
        # Add timestamp to each row
        for row in rows:
            row["_inserted_at"] = datetime.now().isoformat()
            self._tables[table_name].append(row)
        
        logger.info("mock_rows_inserted",
            table=table_name,
            count=len(rows)
        )
    
    def query(self, sql: str) -> List[Dict[str, Any]]:
        """Simulate running a query.
        
        Args:
            sql: SQL query string
            
        Returns:
            Query results
        """
        # Simple mock - return recent health metrics
        if "health_metrics" in sql.lower():
            return self._tables.get("health_metrics", [])[-10:]
        elif "alerts" in sql.lower():
            return [a for a in self._tables.get("alerts", []) if not a.get("resolved_at")]
        else:
            return []
    
    def get_table_data(self, table_name: str) -> List[Dict[str, Any]]:
        """Get all data from a mock table.
        
        Args:
            table_name: Table to retrieve
            
        Returns:
            All rows in the table
        """
        return self._tables.get(table_name, [])
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about stored data.
        
        Returns:
            Dictionary of table names to row counts
        """
        return {
            table: len(rows) 
            for table, rows in self._tables.items()
        }