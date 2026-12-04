#!/usr/bin/env python3
"""Compute error rates by endpoint and by hour from an nginx/Apache access log.

Usage: python3 analyze_server_log.py <server.log> <output_dir>

Writes:
  - error_rates_by_endpoint.csv
  - error_rates_by_hour.csv
  - status_code_distribution.csv
And prints a summary to stdout.

An "error" is any response with HTTP status >= 400 (4xx client errors and
5xx server errors are also broken out separately).
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LOG_LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<endpoint>\S+) (?P<protocol>[^"]+)" '
    r'(?P<status>\d{3}) (?P<bytes>\S+)'
)


def parse(path):
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            m = LOG_LINE.match(line)
            if not m:
                print(f"WARNING: unparseable line {lineno}: {line.strip()!r}", file=sys.stderr)
                continue
            status = int(m.group("status"))
            hour = m.group("time").split(":")[1]  # 27/Oct/2026:04:46:48 -> "04"
            yield m.group("endpoint"), hour, status


def summarize(rows):
    by_endpoint = defaultdict(Counter)   # endpoint -> {total, err4xx, err5xx}
    by_hour = defaultdict(Counter)       # hour -> {total, err4xx, err5xx}
    statuses = Counter()

    for endpoint, hour, status in rows:
        statuses[status] += 1
        for bucket in (by_endpoint[endpoint], by_hour[hour]):
            bucket["total"] += 1
            if 400 <= status < 500:
                bucket["4xx"] += 1
            elif status >= 500:
                bucket["5xx"] += 1

    return by_endpoint, by_hour, statuses


def write_csv(path, rows, header):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def main():
    log_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)

    by_endpoint, by_hour, statuses = summarize(parse(log_path))

    # --- By endpoint (sorted by error rate, worst first) ---
    ep_rows = []
    for ep, c in by_endpoint.items():
        errs = c["4xx"] + c["5xx"]
        ep_rows.append([ep, c["total"], c["4xx"], c["5xx"], errs, f"{errs / c['total']:.1%}"])
    ep_rows.sort(key=lambda r: (-float(r[5].rstrip("%")), -r[1]))
    write_csv(out_dir / "error_rates_by_endpoint.csv",
              ep_rows, ["endpoint", "total_requests", "client_errors_4xx",
                        "server_errors_5xx", "errors_total", "error_rate"])

    # --- By hour (chronological) ---
    hr_rows = []
    for hr, c in sorted(by_hour.items()):
        errs = c["4xx"] + c["5xx"]
        hr_rows.append([f"{hr}:00-{hr}:59", c["total"], c["4xx"], c["5xx"],
                        errs, f"{errs / c['total']:.1%}"])
    write_csv(out_dir / "error_rates_by_hour.csv",
              hr_rows, ["hour_utc", "total_requests", "client_errors_4xx",
                        "server_errors_5xx", "errors_total", "error_rate"])

    # --- Status code distribution ---
    st_rows = sorted(statuses.items())
    write_csv(out_dir / "status_code_distribution.csv", st_rows,
              ["status_code", "count"])

    total = sum(statuses.values())
    total_err = sum(v for k, v in statuses.items() if k >= 400)
    print(f"Parsed {total} requests from {log_path.name}")
    print(f"Overall error rate (status >= 400): {total_err}/{total} = {total_err / total:.1%}")
    print("Status codes:", dict(sorted(statuses.items())))
    print()
    print("By endpoint (error rate):")
    for r in ep_rows:
        print(f"  {r[0]:<14} {r[5]:>6}  ({r[4]}/{r[1]})")
    print()
    print("By hour (error rate):")
    for r in hr_rows:
        print(f"  {r[0]:<12} {r[5]:>6}  ({r[4]}/{r[1]})")


if __name__ == "__main__":
    main()
