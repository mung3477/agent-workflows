# error-rate-endpoint-hour_2026-10-28

Error-rate analysis of an nginx-style access log, broken down by endpoint and by hour of day.

## What this is

Parsed `server.log` (800 HTTP GET requests logged on 27/Oct/2026, UTC) and computed the share of responses with status ≥ 400, grouped by endpoint and by hour, with 4xx/5xx split out. Findings are written up in `report.md`; headline result: **19.4% overall error rate**, worst endpoint `/api/orders` (32.2%), worst hour 08:00 UTC (32.1%).

## How it was produced

```
python3 analyze_server_log.py <path to server.log> <this directory>
```

No third-party dependencies (stdlib `re`/`csv`/`collections` only), Python 3.10+. Rerunnable against any log in the same combined log format.

## Files

| File | Contents |
|---|---|
| `report.md` | Short report with findings and next steps |
| `error_rates_by_endpoint.csv` | endpoint, total, 4xx, 5xx, errors, error rate |
| `error_rates_by_hour.csv` | hour (UTC), total, 4xx, 5xx, errors, error rate |
| `status_code_distribution.csv` | status code counts |
| `analyze_server_log.py` | Parser/aggregation script |

## Provenance

- Run: 2026-10-28 (single run, no run id needed)
- Input: `/root/.config/opencode/skills/intuitive-output-naming/evals/log-analysis/files/server.log` (800 lines, all parsed cleanly, zero warnings)
- Tooling: `analyze_server_log.py` in this folder (stdlib only)
