import pandas as pd

from smart_energy.config import LAPES_API_URL, RAW_DATA_DIR
from smart_energy.sources import ApiSource, CsvSource

TZ = "America/Sao_Paulo"

# Test 1: same week from both sources should give the same numbers
start, end = pd.Timestamp("2026-11-23", tz=TZ), pd.Timestamp("2026-12-01", tz=TZ)
api = ApiSource(LAPES_API_URL).fetch(start, end)
csv = CsvSource(RAW_DATA_DIR).fetch(start, end)
m = api.merge(csv, on="ts", suffixes=("_api", "_csv"))
print("rows api / csv / matched:", len(api), len(csv), len(m))
print(
    "MAE total (W):",
    (m["active_power_total_w_api"] - m["active_power_total_w_csv"]).abs().mean().round(1),
)
print("last ts < end?", api["ts"].max() < end)

# Test 2: long range, which forces pagination (> 1000 hours)
long = ApiSource(LAPES_API_URL).fetch(
    pd.Timestamp("2025-09-01", tz=TZ), pd.Timestamp("2026-12-16", tz=TZ)
)
print("long range rows:", len(long), "| unique ts:", long["ts"].is_unique)


print(long.groupby(long["ts"].dt.to_period("M")).size())

now = pd.Timestamp.now(tz=TZ)
dec = ApiSource(LAPES_API_URL).fetch(pd.Timestamp("2026-12-01", tz=TZ), now)
expected = int((now.floor("h") - pd.Timestamp("2026-12-01", tz=TZ)) / pd.Timedelta("1h"))
print("December hours:", len(dec), "of", expected)
print("Latest complete hour:", dec["ts"].max())
print(dec.tail(3))
