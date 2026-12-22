import os
import pandas as pd
from typing import Dict, Optional
from src.utils.logger import get_logger

logger = get_logger("DataLoader")

class DataLoader:
    def __init__(self, data_dir: str = "data/sample"):
        self.data_dir = data_dir

    def _read_tabular_file(self, base_name: str, explicit_filename: Optional[str] = None, required: bool = True) -> pd.DataFrame:
        """Load a dataset from parquet, csv, or xlsx in self.data_dir."""
        candidates = []
        if explicit_filename:
            candidates.append(explicit_filename)
        candidates.extend([
            f"{base_name}.parquet",
            f"{base_name}.csv",
            f"{base_name}.xlsx",
        ])
        for name in candidates:
            path = os.path.join(self.data_dir, name)
            if os.path.exists(path):
                ext = os.path.splitext(path)[1].lower()
                logger.info(f"Loading {base_name} data from {ext}: {path}")
                if ext == ".parquet":
                    return pd.read_parquet(path)
                if ext in (".xlsx", ".xls"):
                    return pd.read_excel(path, engine="openpyxl")
                return pd.read_csv(path)

        if required:
            raise FileNotFoundError(f"No {base_name} data found in {self.data_dir} (.parquet/.csv/.xlsx)")
        logger.warning(f"Optional {base_name} file not found in {self.data_dir}. Returning empty DataFrame.")
        return pd.DataFrame()

    def load_cost_data(self, filename: Optional[str] = None) -> pd.DataFrame:
        return self._read_tabular_file("aws_cost_usage", filename, required=True)

    def load_metrics_data(self, filename: Optional[str] = None) -> pd.DataFrame:
        df = self._read_tabular_file("resource_metrics", filename, required=False)
        if df.empty and filename is None:
            # Check default sample fallback if user only uploaded cost file
            sample_csv = os.path.join("data/sample", "resource_metrics.csv")
            if self.data_dir != "data/sample" and os.path.exists(sample_csv):
                logger.info("Metrics not provided in upload dir; synthesizing neutral metrics baseline.")
                return pd.DataFrame(columns=["timestamp", "resource_id", "cpu_utilization", "memory_utilization"])
            raise FileNotFoundError(f"No metrics data found in {self.data_dir}")
        return df

    def load_metadata(self, filename: str = "resource_metadata.csv") -> pd.DataFrame:
        return self._read_tabular_file("resource_metadata", filename, required=False)

    def load_events_data(self, filename: str = "aws_events.csv") -> pd.DataFrame:
        return self._read_tabular_file("aws_events", filename, required=False)

    def load_all(self) -> Dict[str, pd.DataFrame]:
        return {
            "cost": self.load_cost_data(),
            "metrics": self.load_metrics_data(),
            "metadata": self.load_metadata(),
            "events": self.load_events_data()
        }
