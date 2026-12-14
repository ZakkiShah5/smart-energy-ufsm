# Data dictionary: ISSO WHITE BOX export (meter "Energia V2 Consumo - Geral", CCNE Annex C)

## Source

- System: ISSO WHITE BOX, manual CSV export (max 3 months per file)
- Landing zone: data/raw/isso/ (read-only, never edited or renamed)
- File format: UTF-8 with BOM, comma-separated, quoted, '.' decimal
- Interval: 1 hour (one row per hour, stamped HH:00:00)
- Coverage: 2025-09-01 00:00 to 2026-11-30 23:00 (5 files, 10,936 rows)

## Columns

| Source name                                      | Standard name        | Type               | Unit | Nullable (raw) | Meaning                                                                                               |
| ------------------------------------------------ | -------------------- | ------------------ | ---- | -------------- | ----------------------------------------------------------------------------------------------------- |
| Data                                             | ts                   | datetime, tz-aware | n/a  | no             | Local time America/Sao_Paulo, format dd/mm/yyyy HH:MM:SS. Assumed instantaneous sample at HH:00 (A1). |
| P. Ativa Fund+Harm                               | active_power_total_w | float              | W    | yes            | Net active power of the whole building (fundamental + harmonics). Negative = solar export.            |
| P. Ativa Fund+Harm A<exact phase A name></exact> | active_power_a_w     | float              | W    | yes            | Active power on phase A                                                                               |
| P. Ativa Fund+Harm B<exact phase B name></exact> | active_power_b_w     | float              | W    | yes            | Active power on phase B                                                                               |
| P. Ativa Fund+Harm C<exact phase C name></exact> | active_power_c_w     | float              | W    | yes            | Active power on phase C                                                                               |

Rule: active_power_a_w + active_power_b_w + active_power_c_w = active_power_total_w (checked, holds).

## Known quirks

- Outage marker rows: after each outage, ISSO writes one row stamped HH:59:59 with empty power values. It is not a real reading; drop it in the clean layer.
- Negative values: from 2026-09-05, at weekend middays (min about -1.7 kW). Solar PV installed Sep 2026 (confirmed), so the meter measures NET load. Valid data, do not remove.
- Missing hours (8 in total):
  - 2025-10-17 07:00-08:00 (2 h)
  - 2026-06-21 15:00-16:00 (2 h)
  - 2026-07-19 11:00-14:00 (4 h)
- Peak about 64 kW.

## Assumptions (see docs/assumptions.md)

- A1: Values are in W and are instantaneous samples at HH:00, not hourly averages. Unconfirmed with ISSO. If they are averages, hourly kWh = value / 1000 exactly; if samples, it is an approximation.
- A2: Timestamps are local Brazil time (America/Sao_Paulo, no daylight saving since 2019).
