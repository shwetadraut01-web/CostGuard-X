from datetime import datetime, timedelta
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from src.utils.logger import get_logger

logger = get_logger("ForecastEngine")


class ForecastEngine:
    """30-day AWS cost forecasting engine using statsmodels ARIMA with statistical fallback."""

    @staticmethod
    def forecast_next_30_days(daily_trends: List[Dict[str, Any]], horizon_days: int = 30) -> Dict[str, Any]:
        if not daily_trends:
            return {
                "model_used": "None",
                "history": [],
                "forecast": [],
                "current_30d_total": 0.0,
                "forecast_next_30d_total": 0.0,
                "pct_change": 0.0,
            }

        df = pd.DataFrame(daily_trends).copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").tail(90).reset_index(drop=True)
        series = df["cost"].astype(float).values
        last_date = df["date"].iloc[-1]

        predicted: np.ndarray
        lower: np.ndarray
        upper: np.ndarray
        model_used = "ARIMA(1,1,1)"

        try:
            if len(series) < 10:
                raise ValueError("Series too short for ARIMA")
            from statsmodels.tsa.arima.model import ARIMA

            model = ARIMA(series, order=(1, 1, 1))
            fitted = model.fit()
            fc_res = fitted.get_forecast(steps=horizon_days)
            predicted = np.clip(np.asarray(fc_res.predicted_mean, dtype=float), 0.0, None)
            conf_int = np.asarray(fc_res.conf_int(alpha=0.10), dtype=float)
            lower = np.clip(conf_int[:, 0], 0.0, None)
            upper = np.clip(conf_int[:, 1], 0.0, None)
        except Exception as exc:
            logger.warning(f"ARIMA fallback activated ({exc}); using damped linear trend.")
            model_used = "Damped Linear Trend (Fallback)"
            x = np.arange(len(series), dtype=float)
            slope, intercept = np.polyfit(x, series, 1) if len(series) >= 2 else (0.0, float(series[-1]))
            std = float(np.std(series)) if len(series) >= 2 else float(series[-1]) * 0.1
            future_x = np.arange(len(series), len(series) + horizon_days, dtype=float)
            # Damping avoids runaway linear extrapolation
            damped_step = slope * 0.5
            predicted = np.clip(intercept + slope * (len(series) - 1) + damped_step * (future_x - (len(series) - 1)), 0.0, None)
            margin = 1.645 * max(std, 1.0)
            lower = np.clip(predicted - margin, 0.0, None)
            upper = np.clip(predicted + margin, 0.0, None)

        forecast_points = []
        for idx in range(horizon_days):
            d_str = (last_date + timedelta(days=idx + 1)).strftime("%Y-%m-%d")
            forecast_points.append({
                "date": d_str,
                "predicted_cost": round(float(predicted[idx]), 2),
                "lower_bound": round(float(lower[idx]), 2),
                "upper_bound": round(float(upper[idx]), 2),
            })

        recent_30 = series[-30:] if len(series) >= 30 else series
        current_30d_total = float(np.sum(recent_30)) * (30.0 / max(1, len(recent_30)))
        forecast_next_30d_total = float(np.sum(predicted))
        pct_change = ((forecast_next_30d_total - current_30d_total) / current_30d_total * 100.0) if current_30d_total > 0 else 0.0

        history_points = [
            {"date": row["date"].strftime("%Y-%m-%d"), "actual_cost": round(float(row["cost"]), 2)}
            for _, row in df.iterrows()
        ]

        return {
            "model_used": model_used,
            "history": history_points,
            "forecast": forecast_points,
            "current_30d_total": round(current_30d_total, 2),
            "forecast_next_30d_total": round(forecast_next_30d_total, 2),
            "pct_change": round(pct_change, 1),
        }
