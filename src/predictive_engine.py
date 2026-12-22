from typing import Any, Dict, List
import numpy as np
import pandas as pd
from src.utils.logger import get_logger

logger = get_logger("PredictiveEngine")


class PredictiveEngine:
    """Additional predictive anomaly layer using Isolation Forest alongside No-ML statistical_detector."""

    @staticmethod
    def predict_next_day_anomalies(df_features: pd.DataFrame) -> List[Dict[str, Any]]:
        if df_features is None or df_features.empty:
            return []

        alerts: List[Dict[str, Any]] = []
        try:
            from sklearn.ensemble import IsolationForest
            has_sklearn = True
        except ImportError:
            has_sklearn = False

        for rid, group in df_features.groupby("resource_id"):
            g = group.sort_values("timestamp").tail(90).copy()
            if len(g) < 5:
                continue

            srv = str(g["service"].iloc[-1]) if "service" in g.columns else "AWS"
            env = str(g["environment"].iloc[-1]) if "environment" in g.columns else "unknown"
            feat_cols = [c for c in ["cost", "cpu_utilization", "memory_utilization", "cost_pct_change"] if c in g.columns]
            X = g[feat_cols].fillna(0.0).values

            # Project tomorrow's vector from recent 3-day velocity
            recent_mean = np.mean(X[-3:], axis=0)
            prev_mean = np.mean(X[-6:-3], axis=0) if len(X) >= 6 else recent_mean
            tomorrow_vec = np.clip(recent_mean + 0.6 * (recent_mean - prev_mean), 0.0, None).reshape(1, -1)

            is_pred_anomaly = False
            risk_score = 0.0

            if has_sklearn:
                clf = IsolationForest(contamination=0.1, random_state=42, n_estimators=50)
                clf.fit(X)
                pred = int(clf.predict(tomorrow_vec)[0])
                raw_score = float(-clf.decision_function(tomorrow_vec)[0])
                is_pred_anomaly = pred == -1
                risk_score = round(min(99.0, max(10.0, (raw_score + 0.3) * 100.0)), 1)
            else:
                costs = g["cost"].values
                med = float(np.median(costs))
                mad = float(np.median(np.abs(costs - med)))
                pred_c = float(tomorrow_vec[0][0])
                rz = abs(0.6745 * (pred_c - med) / mad) if mad > 0 else 0.0
                is_pred_anomaly = rz >= 2.2
                risk_score = round(min(99.0, rz * 25.0), 1)

            if is_pred_anomaly:
                pred_cost = round(float(tomorrow_vec[0][0]), 2)
                alerts.append({
                    "resource_id": rid,
                    "service": srv,
                    "environment": env.upper(),
                    "model": "IsolationForest (Additional Layer)",
                    "predicted_tomorrow_cost": pred_cost,
                    "risk_score": risk_score,
                    "warning_message": f"Warning: High chance of anomaly tomorrow for {srv} ({rid})",
                })

        return alerts
