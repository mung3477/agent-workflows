# Server Log Error Rate Analysis

**Input:** `server.log` (800 requests, all `GET`, all logged on 27/Oct/2026, timestamps in UTC)
**Definition:** an "error" is any response with HTTP status ≥ 400. 4xx (client) and 5xx (server) errors are broken out separately.

## Headline numbers

- **Overall error rate: 19.4%** (155 of 800 requests).
- Status distribution: `200` 645 · `404` 77 · `500` 61 · `401` 17.
- Error profile: 94 client errors (11.8%) and 61 server errors (7.6%).

## Error rate by endpoint (worst first)

| Endpoint     | Requests | 4xx | 5xx | Errors | Error rate |
|--------------|---------:|----:|----:|-------:|-----------:|
| `/api/orders` | 149 | 32 | 16 | 48 | **32.2%** |
| `/api/search` | 151 | 24 | 15 | 39 | **25.8%** |
| `/api/users`  | 178 | 21 | 18 | 39 | **21.9%** |
| `/api/login`  | 168 | 17 |  0 | 26 | **15.5%** |
| `/health`     | 154 |  0 |  3 |  3 | **1.9%**  |

**Findings:**
- `/api/orders` is the unhealthiest endpoint — nearly 1 in 3 requests fails, and it has the highest count of *both* 404s (32) and 500s (16).
- `/api/login` errors are **exclusively 401s** (17 of 17) — authentication failures, no crashes. ~10% of login attempts fail auth.
- The three data endpoints (`orders`, `search`, `users`) mix 404s and 500s; each runs a ~10% server-error (500) rate, which points to genuine backend instability rather than just bad requests.
- `/health` is nearly clean (3 errors out of 154, all 500s), so the service itself is alive — problems are specific to the API routes.

## Error rate by hour (UTC)

| Hour | Requests | Errors | Rate | | Hour | Requests | Errors | Rate |
|------|---------:|-------:|-----:|---|------|---------:|-------:|-----:|
| 00:00 | 30 | 6 | 20.0% | | 12:00 | 33 | 6 | 18.2% |
| 01:00 | 35 | 5 | 14.3% | | 13:00 | 32 | 5 | 15.6% |
| 02:00 | 31 | 6 | 19.4% | | 14:00 | 35 | 6 | 17.1% |
| 03:00 | 30 | 5 | 16.7% | | 15:00 | 38 | 8 | 21.1% |
| 04:00 | 32 | 6 | 18.8% | | 16:00 | 39 | 9 | 23.1% |
| 05:00 | 34 | 8 | 23.5% | | 17:00 | 29 | 6 | 20.7% |
| 06:00 | 30 | 4 | 13.3% | | 18:00 | 31 | 5 | 16.1% |
| 07:00 | 34 | 9 | 26.5% | | 19:00 | 37 | 6 | 16.2% |
| **08:00** | 28 | 9 | **32.1%** | | 20:00 | 31 | 7 | 22.6% |
| 09:00 | 38 | 9 | 23.7% | | 21:00 | 26 | 5 | 19.2% |
| 10:00 | 33 | 7 | 21.2% | | 22:00 | 37 | 4 | 10.8% |
| 11:00 | 34 | 6 | 17.6% | | 23:00 | 43 | 8 | 18.6% |

**Findings:**
- Error rate is elevated all day (never below ~11%) — there is no "quiet" period.
- **Peak: 08:00 UTC at 32.1%**, with a morning cluster around it (05:00–10:00 all ≥ 21%). A secondary bump appears at 16:00 (23.1%) and 20:00 (22.6%).
- **Best hour: 22:00 UTC at 10.8%**, followed by 06:00 (13.3%) and 01:00 (14.3%).
- Caveat: with only ~26–43 requests per hour, single-hour rates are noisy (one request swings a rate by ~3 points). The morning cluster is a trend across several hours, not a single-hour spike, so it is more trustworthy than any individual value.

## Suggested next steps

1. Investigate `/api/orders` first — highest 404 *and* 500 counts.
2. Pull application logs for the 61 `500`s to see if they share a stack trace, especially during the 07:00–09:00 window.
3. Check whether the 17 login 401s are a brute-force pattern (look at source IPs).

## Files

- `error_rates_by_endpoint.csv` — per-endpoint totals and error rates
- `error_rates_by_hour.csv` — per-hour totals and error rates
- `status_code_distribution.csv` — raw status code counts
- `analyze_server_log.py` — the parser/aggregation script (rerunnable)
- `README.md` — provenance of this analysis
