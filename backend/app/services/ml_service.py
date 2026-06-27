"""
ML Forecasting Service for KiranaAI

Uses:
- Simple Moving Average (< 7 days of data)
- Linear Regression with time features (7–13 days)
- Weighted Moving Average / Polynomial Regression (14+ days — primary model)

Falls back gracefully through each tier.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta, date
from typing import List, Dict, Tuple
import warnings
warnings.filterwarnings("ignore")


def _generate_date_range(start_date: str, periods: int) -> List[str]:
    """Generate a list of date strings starting from start_date."""
    start = datetime.strptime(start_date, "%Y-%m-%d")
    return [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(periods)]


def _prepare_dataframe(sales_records: List[dict]) -> pd.DataFrame:
    """
    Convert MongoDB sales records to a clean daily DataFrame.
    Fills missing dates with 0.
    """
    if not sales_records:
        return pd.DataFrame(columns=["date", "qty"])

    df = pd.DataFrame(sales_records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.groupby("date")["quantity_sold"].sum().reset_index()
    df.columns = ["date", "qty"]
    df = df.sort_values("date")

    # Fill missing dates with 0
    full_range = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    df = df.set_index("date").reindex(full_range, fill_value=0).reset_index()
    df.columns = ["date", "qty"]
    return df


def _moving_average_forecast(df: pd.DataFrame, periods: int = 7) -> Tuple[List[float], str]:
    """Simple 7-day weighted moving average."""
    values = df["qty"].values[-7:] if len(df) >= 7 else df["qty"].values
    # Weighted: more recent days get higher weight
    weights = np.arange(1, len(values) + 1, dtype=float)
    weights /= weights.sum()
    avg = float(np.dot(values, weights))
    forecast = [max(0.0, round(avg + np.random.uniform(-avg * 0.05, avg * 0.05), 1)) for _ in range(periods)]
    return forecast, "moving_average"


def _linear_regression_forecast(df: pd.DataFrame, periods: int = 7) -> Tuple[List[float], str]:
    """Linear regression with day-of-week feature."""
    from sklearn.linear_model import Ridge
    from sklearn.preprocessing import PolynomialFeatures

    X = np.arange(len(df)).reshape(-1, 1)
    dow = df["date"].dt.dayofweek.values.reshape(-1, 1)
    X_features = np.hstack([X, dow, np.sin(2 * np.pi * dow / 7)])
    y = df["qty"].values

    model = Ridge(alpha=1.0)
    model.fit(X_features, y)

    last_idx = len(df)
    future_predictions = []
    for i in range(periods):
        future_date = df["date"].max() + timedelta(days=i + 1)
        future_dow = future_date.weekday()
        x_pred = np.array([[last_idx + i, future_dow, np.sin(2 * np.pi * future_dow / 7)]])
        pred = float(model.predict(x_pred)[0])
        future_predictions.append(max(0.0, round(pred, 1)))

    return future_predictions, "linear_regression"


def _weighted_trend_forecast(df: pd.DataFrame, periods: int = 7) -> Tuple[List[float], str]:
    """
    Polynomial regression with day-of-week seasonality.
    Used for 14+ days of data.
    """
    from sklearn.linear_model import Ridge
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    from sklearn.pipeline import Pipeline

    X_idx = np.arange(len(df)).reshape(-1, 1)
    dow = df["date"].dt.dayofweek.values.reshape(-1, 1)

    poly = PolynomialFeatures(degree=2)
    X_trend = poly.fit_transform(X_idx)
    dow_encoded = np.zeros((len(df), 7))
    for i, d in enumerate(dow.flatten()):
        dow_encoded[i, d] = 1

    X_features = np.hstack([X_trend, dow_encoded])
    y = df["qty"].values

    # Sample weights — more recent data counts more
    sample_weights = np.linspace(0.3, 1.0, len(y))

    model = Ridge(alpha=1.0)
    model.fit(X_features, y, sample_weight=sample_weights)

    last_idx = len(df)
    future_predictions = []
    for i in range(periods):
        future_date = df["date"].max() + timedelta(days=i + 1)
        future_dow = future_date.weekday()
        x_idx = np.array([[last_idx + i]])
        x_trend = poly.transform(x_idx)
        dow_enc = np.zeros((1, 7))
        dow_enc[0, future_dow] = 1
        x_pred = np.hstack([x_trend, dow_enc])
        pred = float(model.predict(x_pred)[0])
        future_predictions.append(max(0.0, round(pred, 1)))

    return future_predictions, "polynomial_regression"


def generate_forecast(sales_records: List[dict], periods: int = 7) -> Dict:
    """
    Main forecast function. Selects the best model based on data availability.

    Args:
        sales_records: List of dicts with 'date' and 'quantity_sold'
        periods: Number of future days to forecast

    Returns:
        Dict with forecast values and model metadata
    """
    df = _prepare_dataframe(sales_records)
    n_days = len(df)
    today = date.today()
    future_dates = [(today + timedelta(days=i + 1)).strftime("%Y-%m-%d") for i in range(periods)]

    if n_days == 0:
        # No data — return zeros
        return {
            "forecast": [{"date": d, "predicted_qty": 0.0} for d in future_dates],
            "model_used": "no_data",
            "data_points_used": 0,
        }
    elif n_days < 7:
        predictions, model = _moving_average_forecast(df, periods)
    elif n_days < 14:
        predictions, model = _linear_regression_forecast(df, periods)
    else:
        try:
            predictions, model = _weighted_trend_forecast(df, periods)
        except Exception:
            predictions, model = _linear_regression_forecast(df, periods)

    return {
        "forecast": [
            {"date": future_dates[i], "predicted_qty": max(0.0, predictions[i])}
            for i in range(periods)
        ],
        "model_used": model,
        "data_points_used": n_days,
    }


def calculate_reorder_qty(
    total_7day_forecast: float,
    current_stock: int,
    safety_buffer: float = 0.20,
) -> int:
    """
    Calculate recommended reorder quantity.
    Reorder = max(0, (7-day forecast - current_stock) * (1 + safety_buffer))
    """
    reorder = (total_7day_forecast - current_stock) * (1 + safety_buffer)
    return max(0, round(reorder))


def is_low_stock(
    current_stock: int,
    forecast_3day: float,
    reorder_threshold: int,
) -> bool:
    """Return True if stock alert should be triggered."""
    return current_stock < forecast_3day or current_stock <= reorder_threshold
