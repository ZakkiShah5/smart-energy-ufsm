"""Compare ISSO CSV values with the LAPES API for the same hours (read-only)."""

import json

import pandas as pd
import requests

from smart_energy.config import LAPES_API_URL, RAW_DATA_DIR
from smart_energy.ingest import load_all

FIELD = "potenciaAtivaFundamentalHarmonicaTotal"
START, END = "2026-11-23T03:00:00Z", "2026-12-01T03:00:00Z"  # 23-30 Nov, local midnight to midnight


def fetch(aggregation: str) -> pd.Series:
    params = {
        "meterId": 14,
        "startDate": START,
        "endDate": END,
        "aggregation": aggregation,
        "fields": json.dumps([FIELD]),
        "limit": 5000,
    }
    body = requests.get(f"{LAPES_API_URL}/telemetry", params=params, timeout=60).json()
    if body["pagination"]["hasNextPage"]:
        print(f"WARNING: {aggregation} has more pages, so the comparison is partial")
    rows = {d["time"]: d["measurements"][FIELD] for d in body["data"] if d["measurements"]}
    s = pd.Series(rows, dtype=float)
    s.index = pd.to_datetime(s.index, utc=True)
    return s


csv = load_all(RAW_DATA_DIR).set_index("ts")["active_power_total_w"]
csv.index = csv.index.tz_convert("UTC")

hourly = fetch("1 hour")
five_min = fetch("5 minute")

df = pd.DataFrame(
    {
        "csv": csv,
        "api_avg_next_hour": hourly,  # average of HH:00-HH:59
        "api_avg_prev_hour": hourly.shift(1, freq="h"),  # average of the hour BEFORE HH:00
        "api_5min_at_HH00": five_min,  # close to an instantaneous value at HH:00
    }
).dropna()

print("hours compared:", len(df))
print("\nMean absolute difference vs CSV (W):")
print(df.drop(columns="csv").sub(df["csv"], axis=0).abs().mean().round(1))
print("\nCorrelation with CSV:")
print(df.corr()["csv"].round(4))

diff = df["api_avg_next_hour"] - df["csv"]
print("\nDifference API - CSV (W):")
print(diff.describe().round(1))
print("\n5 biggest differences:")
print(diff.abs().sort_values(ascending=False).head(5).round(1))
print("\nMedian relative difference: %.2f%%" % ((diff.abs() / df["csv"].abs()).median() * 100))
