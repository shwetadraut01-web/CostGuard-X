from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from src.anomaly.statistical_detector import StatisticalAnomalyDetector
from src.features.feature_engineer import FeatureEngineer
from src.waste.fingerprint_engine import WasteFingerprintEngine


class FactoryAdapter:
    """Adapts manufacturing floor telemetry into the CostGuard-X deterministic pipeline schema."""

    @staticmethod
    def generate_sample_factory_data(days: int = 30) -> pd.DataFrame:
        np.random.seed(42)
        end_date = datetime(2026, 12, 22)
        dates = [end_date - timedelta(days=days - 1 - i) for i in range(days)]

        machines = [
            {"machine_id": "Machine-01", "line": "CNC-Assembly-A", "base_energy": 145.0, "base_util": 78.0, "units": 420, "mode": "healthy"},
            {"machine_id": "Machine-02", "line": "Hydraulic-Press-B", "base_energy": 92.0, "base_util": 5.5, "units": 15, "mode": "idle"},
            {"machine_id": "Machine-03", "line": "Robotic-Weld-C", "base_energy": 210.0, "base_util": 14.0, "units": 95, "mode": "overprov"},
            {"machine_id": "Machine-04", "line": "Packaging-Line-D", "base_energy": 68.0, "base_util": 64.0, "units": 610, "mode": "spike"},
        ]

        rows = []
        for idx, d in enumerate(dates):
            ts = d.strftime("%Y-%m-%dT00:00:00Z")
            for m in machines:
                energy = m["base_energy"] + np.random.normal(0, 3.0)
                util = m["base_util"] + np.random.normal(0, 1.5)
                units = m["units"]
                if m["mode"] == "spike" and idx >= days - 2:
                    energy = 195.0
                    util = 32.0
                rows.append({
                    "timestamp": ts,
                    "machine_id": m["machine_id"],
                    "production_line": m["line"],
                    "energy_cost": round(max(1.0, energy), 2),
                    "machine_utilization_pct": round(float(np.clip(util, 0.0, 100.0)), 1),
                    "units_produced": int(max(0, units + np.random.randint(-8, 10))),
                    "runtime_hours": 24.0 if m["mode"] in ("idle", "overprov") else 16.0,
                })
        return pd.DataFrame(rows)

    @staticmethod
    def run_factory_pipeline(df_factory: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        if df_factory is None or df_factory.empty:
            df_factory = FactoryAdapter.generate_sample_factory_data()

        df = df_factory.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

        # Map factory schema -> CostGuard-X canonical schema
        df_cost = pd.DataFrame({
            "timestamp": df["timestamp"],
            "account_id": "factory-plant-01",
            "region": df["production_line"] if "production_line" in df.columns else "Floor-A",
            "service": "FactoryMachinery",
            "resource_id": df["machine_id"],
            "resource_type": "Industrial-xlarge",
            "usage_quantity": df["units_produced"] if "units_produced" in df.columns else 100.0,
            "cost": df["energy_cost"].astype(float),
            "currency": "USD",
            "environment": "production",
            "application": df["production_line"] if "production_line" in df.columns else "Manufacturing",
        })

        df_metrics = pd.DataFrame({
            "timestamp": df["timestamp"],
            "resource_id": df["machine_id"],
            "cpu_utilization": df["machine_utilization_pct"].astype(float),
            "memory_utilization": (df["machine_utilization_pct"].astype(float) * 0.9).clip(0.0, 100.0),
            "runtime_hours": df["runtime_hours"].astype(float) if "runtime_hours" in df.columns else 24.0,
            "storage_gb": 0.0,
            "request_count": df["units_produced"] if "units_produced" in df.columns else 100,
        })

        df_features = FeatureEngineer.engineer_features(df_cost, df_metrics)
        detector = StatisticalAnomalyDetector()
        df_anomalies = detector.detect_anomalies(df_features)
        waste_engine = WasteFingerprintEngine()
        df_waste = waste_engine.analyze_resource_waste(df_features, df_anomalies)

        machine_summaries = []
        total_energy_cost = float(df["energy_cost"].sum())
        total_units = int(df["units_produced"].sum()) if "units_produced" in df.columns else 1
        idle_machine_cost = 0.0

        waste_map = {row["resource_id"]: row for _, row in df_waste.iterrows()} if not df_waste.empty else {}

        for mid, grp in df.groupby("machine_id"):
            m_energy = float(grp["energy_cost"].sum())
            m_units = int(grp["units_produced"].sum()) if "units_produced" in grp.columns else 1
            m_util = float(grp["machine_utilization_pct"].mean())
            cost_per_unit = round(m_energy / max(1, m_units), 4)
            w = waste_map.get(mid)
            is_idle_or_waste = bool(w["is_waste"]) if w is not None else (m_util < 15.0)
            if is_idle_or_waste:
                idle_machine_cost += m_energy * 0.55

            machine_summaries.append({
                "machine_id": mid,
                "production_line": str(grp["production_line"].iloc[-1]) if "production_line" in grp.columns else "Floor-A",
                "total_energy_cost": round(m_energy, 2),
                "avg_daily_energy_cost": round(float(grp["energy_cost"].mean()), 2),
                "avg_utilization_pct": round(m_util, 1),
                "total_units_produced": m_units,
                "production_cost_per_unit": cost_per_unit,
                "status": str(w["category"]) if w is not None else ("Idle Energy Waste" if m_util < 15.0 else "Optimal"),
                "is_waste": is_idle_or_waste,
            })

        return {
            "summary": {
                "total_machine_energy_cost": round(total_energy_cost, 2),
                "avg_production_cost_per_unit": round(total_energy_cost / max(1, total_units), 4),
                "idle_machine_cost": round(idle_machine_cost, 2),
                "machines_monitored": len(machine_summaries),
                "anomalies_detected": len(df_anomalies),
            },
            "machines": machine_summaries,
            "anomalies": df_anomalies.to_dict(orient="records") if not df_anomalies.empty else [],
        }
