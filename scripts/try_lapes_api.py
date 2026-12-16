"""Quick manual check of the LAPES API (read-only)."""

import json

import requests

from smart_energy.config import LAPES_API_URL

params = {
    "meterId": 14,  # "Geral" (building main meter)
    "period": "last_6_hours",
    "aggregation": "1 hour",
    "fields": json.dumps(["potenciaAtivaFundamentalHarmonicaTotal"]),
}
r = requests.get(f"{LAPES_API_URL}/telemetry", params=params, timeout=10)
print(r.status_code)
for item in r.json()["data"][:3]:
    print(item["time"], item["measurements"])
