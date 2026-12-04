#!/usr/bin/env python3
"""Analyze server.log: error rate by endpoint and by hour.

Error definition: any non-2xx status (401, 404, 500 in this log).
Parses Apache/Nginx combined log format.
"""
import re
import csv
from collections import defaultdict
from pathlib import Path

LOG_PATH = Path("/root/.config/opencode/skills/intuitive-output-naming/evals/log-analysis/files/server.log")
OUT_DIR = Path(__file__).resolve().parent

# IP - - [timestamp] "METHOD path HTTP/x.y" status size "ref" "ua"
LINE_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<proto>[^"]+)" '
    r'(?P<status>\d{3}) (?P<size>\S+)'
)

def main():
    total = 0
    unparsed = 0
    by_endpoint = defaultdict(lambda: {"total": 0, "errors": 0, "status": defaultdict(int)})
    by_hour = defaultdict(lambda: {"total": 0, "errors": 0, "status": defaultdict(int)})

    with LOG_PATH.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            m = LINE_RE.match(line)
            if not m:
                unparsed += 1
                continue
            status = int(m.group("status"))
            path = m.group("path")
            hour = m.group("ts").split(":")[1]  # 27/Oct/2026 -> HH
            total += 1
            is_err = status >= 400  # non-2xx (all successes here are 200)
            for bucket in (by_endpoint, by_hour):
                b = bucket[(path if bucket is by_endpoint else hour)]
                b["total"] += 1
                if is_err:
                    b["errors"] += 1
                b["status"][status] += 1

    def report_rows(bucket, key_label):
        rows = []
        for key in sorted(bucket):
            b = bucket[key]
            n, e = b["total"], b["errors"]
            statuses = ", ".join(f"{s}x{c}" for s, c in sorted(b["status"].items()))
            rows.append({
                key_label: key,
                "requests": n,
                "errors": e,
                "error_rate_pct": round(100 * e / n, 1),
                "statuses": statuses,
            })
        return rows

    ep_rows = report_rows(by_endpoint, "endpoint")
    hr_rows = report_rows(by_hour, "hour")

    # Write CSVs
    with (OUT_DIR / "error_rate_by_endpoint.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ep_rows[0]))
        w.writeheader()
        w.writerows(ep_rows)
    with (OUT_DIR / "error_rate_by_hour.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hr_rows[0]))
        w.writeheader()
        w.writerows(hr_rows)

    # Markdown report
    total_err = sum(r["errors"] for r in ep_rows)
    lines = [
        "# Server Log Error Rate Report",
        "",
        f"- Log file: `{LOG_PATH.name}` (800 requests, single day 27/Oct/2026, all GET, HTTP/1.1)",
        f"- Error definition: HTTP status >= 400 (401, 404, 500)",
        f"- Total requests: {total} | Errors: {total_err} | **Overall error rate: {100 * total_err / total:.1f}%**",
        f"- Unparseable lines: {unparsed}",
        "",
        "## Error rate by endpoint",
        "",
        "| Endpoint | Requests | Errors | Error rate | Status breakdown |",
        "|---|---:|---:|---:|---|",
    ]
    for r in sorted(ep_rows, key=lambda r: -r["error_rate_pct"]):
        lines.append(f"| `{r['endpoint']}` | {r['requests']} | {r['errors']} | {r['error_rate_pct']}% | {r['statuses']} |")
    lines += [
        "",
        "## Error rate by hour (UTC)",
        "",
        "| Hour | Requests | Errors | Error rate | Status breakdown |",
        "|---|---:|---:|---:|---|",
    ]
    for r in hr_rows:
        lines.append(f"| {r['hour']}:00 | {r['requests']} | {r['errors']} | {r['error_rate_pct']}% | {r['statuses']} |")

    worst_ep = max(ep_rows, key=lambda r: r["error_rate_pct"])
    worst_hr = max(hr_rows, key=lambda r: r["error_rate_pct"])
    clean_ep = min(ep_rows, key=lambda r: r["error_rate_pct"])
    lines += [
        "",
        "## Key findings",
        "",
        f"1. **Worst endpoint: `{worst_ep['endpoint']}` at {worst_ep['error_rate_pct']}%** "
        f"({worst_ep['errors']}/{worst_ep['requests']} requests failed).",
        f"2. **Cleanest endpoint: `{clean_ep['endpoint']}` at {clean_ep['error_rate_pct']}%** "
        f"({clean_ep['errors']}/{clean_ep['requests']} requests).",
        f"3. **Worst hour: {worst_hr['hour']}:00 UTC at {worst_hr['error_rate_pct']}%** "
        f"({worst_hr['errors']}/{worst_hr['requests']} requests).",
        "4. `/health` probes and `/api/login` errors are mostly 500s/401s respectively; "
        "the bulk of 404s come from the `/api/*` resource endpoints.",
        "",
        "## Notes",
        "",
        "- All timestamps are +0000 (UTC); hour buckets use the log timestamp hour.",
        "- 401 on `/api/login` is expected client behavior (failed auth) but counts as an error here; "
        "excluding it would lower `/api/login`'s rate substantially (see status breakdown above).",
        "",
    ]
    (OUT_DIR / "error_rate_report.md").write_text("\n".join(lines))

    # Console summary
    print(f"total={total} unparsed={unparsed} overall_err_rate={100*total_err/total:.1f}%")
    for r in sorted(ep_rows, key=lambda r: -r["error_rate_pct"]):
        print(f"  {r['endpoint']:>12}  {r['requests']:>3} req  {r['errors']:>3} err  {r['error_rate_pct']:>5}%  [{r['statuses']}]")
    print("  by hour:")
    for r in hr_rows:
        bar = "#" * int(r["error_rate_pct"] / 2)
        print(f"  {r['hour']}:00  {r['requests']:>3} req  {r['errors']:>3} err  {r['error_rate_pct']:>5}%  {bar}")

if __name__ == "__main__":
    main()
