# Server Log Error Rate Report

- Log file: `server.log` (800 requests, single day 27/Oct/2026, all GET, HTTP/1.1)
- Error definition: HTTP status >= 400 (401, 404, 500)
- Total requests: 800 | Errors: 155 | **Overall error rate: 19.4%**
- Unparseable lines: 0

## Error rate by endpoint

| Endpoint | Requests | Errors | Error rate | Status breakdown |
|---|---:|---:|---:|---|
| `/api/orders` | 149 | 48 | 32.2% | 200x101, 404x32, 500x16 |
| `/api/search` | 151 | 39 | 25.8% | 200x112, 404x24, 500x15 |
| `/api/users` | 178 | 39 | 21.9% | 200x139, 404x21, 500x18 |
| `/api/login` | 168 | 26 | 15.5% | 200x142, 401x17, 500x9 |
| `/health` | 154 | 3 | 1.9% | 200x151, 500x3 |

## Error rate by hour (UTC)

| Hour | Requests | Errors | Error rate | Status breakdown |
|---|---:|---:|---:|---|
| 00:00 | 30 | 6 | 20.0% | 200x24, 401x2, 404x1, 500x3 |
| 01:00 | 35 | 5 | 14.3% | 200x30, 404x1, 500x4 |
| 02:00 | 31 | 6 | 19.4% | 200x25, 404x4, 500x2 |
| 03:00 | 30 | 5 | 16.7% | 200x25, 401x1, 404x2, 500x2 |
| 04:00 | 32 | 6 | 18.8% | 200x26, 404x4, 500x2 |
| 05:00 | 34 | 8 | 23.5% | 200x26, 404x4, 500x4 |
| 06:00 | 30 | 4 | 13.3% | 200x26, 404x3, 500x1 |
| 07:00 | 34 | 9 | 26.5% | 200x25, 401x1, 404x5, 500x3 |
| 08:00 | 28 | 9 | 32.1% | 200x19, 401x2, 404x3, 500x4 |
| 09:00 | 38 | 9 | 23.7% | 200x29, 404x5, 500x4 |
| 10:00 | 33 | 7 | 21.2% | 200x26, 404x3, 500x4 |
| 11:00 | 34 | 6 | 17.6% | 200x28, 404x5, 500x1 |
| 12:00 | 33 | 6 | 18.2% | 200x27, 401x1, 404x3, 500x2 |
| 13:00 | 32 | 5 | 15.6% | 200x27, 404x3, 500x2 |
| 14:00 | 35 | 6 | 17.1% | 200x29, 401x1, 404x5 |
| 15:00 | 38 | 8 | 21.1% | 200x30, 404x3, 500x5 |
| 16:00 | 39 | 9 | 23.1% | 200x30, 401x1, 404x4, 500x4 |
| 17:00 | 29 | 6 | 20.7% | 200x23, 401x2, 404x1, 500x3 |
| 18:00 | 31 | 5 | 16.1% | 200x26, 401x1, 404x2, 500x2 |
| 19:00 | 37 | 6 | 16.2% | 200x31, 404x3, 500x3 |
| 20:00 | 31 | 7 | 22.6% | 200x24, 401x1, 404x5, 500x1 |
| 21:00 | 26 | 5 | 19.2% | 200x21, 401x1, 404x3, 500x1 |
| 22:00 | 37 | 4 | 10.8% | 200x33, 401x1, 404x3 |
| 23:00 | 43 | 8 | 18.6% | 200x35, 401x2, 404x2, 500x4 |

## Key findings

1. **Overall error rate is 19.4%** (155/800) — high for a production service.
2. **Worst endpoint: `/api/orders` at 32.2%** (48/149 failed), followed by `/api/search` (25.8%) and `/api/users` (21.9%). All three fail mostly with 404s, suggesting missing/invalid record lookups rather than crashes (500s are a minority everywhere).
3. **Cleanest endpoint: `/health` at 1.9%** (3/154, all 500s) — health checks almost always succeed.
4. **`/api/login` errors are 17×401 vs 9×500** — most "errors" are failed auth attempts (expected client behavior), so its real server-fault rate is ~5.4% (9/168).
5. **By hour, the error rate is fairly flat: 10.8%–32.1%** with no single catastrophic spike. Worst hours are 08:00 (32.1%), 07:00 (26.5%) and 09:00 (23.7%); quietest is 22:00 (10.8%). Caveat: each hour has only ~26–43 requests, so single-hour rates are noisy (±8pp swings are within sampling noise).

## Notes

- All timestamps are +0000 (UTC); hour buckets use the log timestamp hour.
- 401 on `/api/login` is expected client behavior (failed auth) but counts as an error here; excluding it would lower `/api/login`'s rate substantially (see status breakdown above).
