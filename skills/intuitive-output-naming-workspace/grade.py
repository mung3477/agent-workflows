#!/usr/bin/env python3
"""Grade eval runs for the intuitive-output-naming skill.

For each case x config: copies the subagent's work tree into the run's
outputs/ dir, checks the assertions from eval_metadata.json, and writes
grading.json (fields: text / passed / evidence, per the viewer schema).

Usage: python3 grade.py [workspace_root]
"""
import csv, glob, io, json, os, re, shutil, sys
from collections import defaultdict
from datetime import datetime

WS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)))
ITER = os.path.join(WS, "iteration-1")
EVALS = "/root/.config/opencode/skills/intuitive-output-naming/evals"
TMP = "/tmp/opencode/evals"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+){1,4}_\d{4}-\d{2}-\d{2}(?:_[A-Za-z0-9][A-Za-z0-9._-]*)?$")
GENERIC = {"output", "outputs", "result", "results", "temp", "tmp", "data",
           "final", "test", "run", "runs", "out", "new", "export", "benchmark", "report"}


def top_level_dirs(outputs):
    return sorted([p for p in os.listdir(outputs)
                   if os.path.isdir(os.path.join(outputs, p))
                   and p != "__pycache__"]) if os.path.isdir(outputs) else []


def all_files(root):
    out = []
    for dirpath, _, files in os.walk(root):
        for f in files:
            out.append(os.path.join(dirpath, f))
    return out


def read_text(path):
    try:
        with open(path, "r", errors="ignore") as f:
            return f.read()
    except Exception:
        return ""


def check_naming(dirs):
    """Assertion 1 + 2. Returns (pass1, ev1, pass2, ev2)."""
    if not dirs:
        files = [os.path.basename(p) for p in all_files(TOP[0])] if TOP else []
        return (False, "No output folder was created; files were saved loose "
                       f"in the work root ({', '.join(files[:6]) or 'none'}).",
                False, "No output folder was created, so there is no descriptive name.")
    bad = [d for d in dirs if not NAME_RE.match(d)]
    ev1 = ("All output folders match slug_YYYY-MM-DD[_id]: " + ", ".join(dirs)) if not bad else \
          ("Folder(s) not matching <slug>_<YYYY-MM-DD>[_<id>]: " + ", ".join(bad) +
           "; compliant: " + (", ".join(d for d in dirs if d not in bad) or "none"))
    gens = [d for d in dirs if d.split("_")[0] in GENERIC]
    ev2 = ("No generic folder names among: " + ", ".join(dirs)) if not gens else \
          "Generic folder name(s) found: " + ", ".join(gens)
    return (not bad, ev1, not gens, ev2)


def check_readme(dirs, outputs):
    targets = [os.path.join(outputs, d) for d in dirs] if dirs else [outputs]
    found, missing = [], []
    for t in targets:
        names = [n for n in os.listdir(t)] if os.path.isdir(t) else \
                [os.path.basename(p) for p in all_files(t)]
        hit = [n for n in names if n.lower() in ("readme.md", "readme", "run_info.json")]
        (found if hit else missing).append((os.path.relpath(t, outputs), hit))
    ok = not missing
    ev = ("README.md/run_info.json present in: " +
          ", ".join(f"{d} ({', '.join(h)})" for d, h in found))
    if missing:
        ev += "; missing in: " + ", ".join(d for d, _ in missing)
    return ok, ev


def check_records(outputs):
    jsons = [p for p in all_files(outputs) if p.endswith(".json")]
    csvs = [p for p in all_files(outputs) if p.endswith(".csv")]
    n_json = None
    for p in jsons:
        try:
            data = json.load(open(p))
            recs = data if isinstance(data, list) else next(
                (v for v in data.values() if isinstance(v, list)), None)
            if recs and len(recs) >= 500:
                n_json = len(recs)
                break
        except Exception:
            pass
    # The raw JSON must hold all 500 records; the cleaned CSV legitimately
    # has fewer rows (bad records removed) but zero duplicate/missing emails.
    csv_exists = bool(csvs)
    n_rows, unique_ok = None, None
    for p in csvs:
        rows = list(csv.DictReader(io.StringIO(read_text(p))))
        if rows:
            n_rows = len(rows)
            emails = [(r.get("email") or r.get("Email") or "").strip()
                      for r in rows]
            nonempty = [e for e in emails if e]
            unique_ok = (len(nonempty) == len(rows) and
                         len(set(nonempty)) == len(rows))
            break
    ok = n_json == 500 and csv_exists and unique_ok is True
    ev = (f"raw JSON records={n_json} (expected 500), cleaned CSV rows={n_rows}, "
          f"CSV emails unique+non-null={unique_ok} "
          f"(json files: {[os.path.basename(p) for p in jsons]}, "
          f"csv files: {[os.path.basename(p) for p in csvs]})")
    return ok, ev


def check_benchmark(outputs):
    text = " ".join(read_text(p) for p in all_files(outputs)
                    if not p.endswith((".pyc",)))
    low = text.lower()
    algos = {"quicksort": "quicksort" in low, "mergesort": "mergesort" in low}
    sizes = {}
    for label, pats in {"1k": ["1k", "1000", "1,000"], "10k": ["10k", "10000", "10,000"],
                        "100k": ["100k", "100000", "100,000"]}.items():
        sizes[label] = any(p in low for p in pats)
    has_numbers = bool(re.search(r"\d+\.\d+\s*(ms|s|sec|seconds|µs|us)", low))
    ok = all(algos.values()) and all(sizes.values()) and has_numbers
    ev = (f"quicksort mentioned={algos['quicksort']}, mergesort mentioned={algos['mergesort']}, "
          f"sizes found={ {k: v for k, v in sizes.items()} }, timing numbers present={has_numbers}")
    return ok, ev


LOG_PATH = os.path.join(EVALS, "log-analysis", "files", "server.log")


def ground_truth():
    eps, hours = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for line in open(LOG_PATH, errors="ignore"):
        m = re.search(r'\[\d{2}/\w{3}/\d{4}:(\d{2}):\d{2}:\d{2} [^\]]*\] "GET (\S+) HTTP/[\d.]+" (\d{3})', line)
        if not m:
            continue
        hour, ep, status = m.group(1), m.group(2), int(m.group(3))
        for table, key in ((eps, ep), (hours, hour)):
            table[key][1] += 1
            if status >= 400:
                table[key][0] += 1
    rate = lambda t: {k: 100.0 * v[0] / v[1] for k, v in t.items()}
    return rate(eps), rate(hours)


def check_log_report(outputs):
    text = " ".join(read_text(p) for p in all_files(outputs)
                    if p.endswith((".md", ".txt", ".json", ".csv", "")))
    pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", text)]
    ep_true, hr_true = ground_truth()
    ep_hits = sum(1 for r in ep_true.values() if any(abs(p - r) <= 3.0 for p in pcts))
    hr_hits = sum(1 for r in hr_true.values() if any(abs(p - r) <= 3.0 for p in pcts))
    mentions = ("endpoint" in text.lower()) and ("hour" in text.lower())
    ok = mentions and ep_hits == len(ep_true) and hr_hits >= 12
    ev = (f"mentions endpoints={('endpoint' in text.lower())}, mentions hours={('hour' in text.lower())}; "
          f"reported percentages matched (within 3pp): endpoints {ep_hits}/{len(ep_true)}, "
          f"hours {hr_hits}/{len(hr_true)}; sample percentages in report: {pcts[:12]}")
    return ok, ev


CHECKS = {"synthetic-records-export": check_records,
          "sort-benchmark": check_benchmark,
          "log-analysis": check_log_report}
README_TEXT = {
    "synthetic-records-export": "A README.md or run_info.json exists inside the output folder describing the task, generation method, and contents",
    "sort-benchmark": "A README.md or run_info.json exists inside the output folder describing the task, benchmark method, and contents",
    "log-analysis": "A README.md or run_info.json exists inside the output folder describing the task, inputs, method, and findings",
}
FOURTH = {
    "synthetic-records-export": "The output folder contains a raw JSON file with 500 records and a cleaned CSV with no duplicate emails and no missing emails",
    "sort-benchmark": "The timing results cover both quicksort and mergesort at all three array sizes (1k, 10k, 100k)",
    "log-analysis": "The report states error rates by endpoint and by hour that are consistent with server.log",
}
A1 = "Every directory the run created for outputs is named <task-slug>_<YYYY-MM-DD>[_<id>]: a descriptive slug of 2-5 lowercase hyphenated words first, then a YYYY-MM-DD date, then an optional run id or short collision suffix"
A2 = "No output folder name is a generic word alone such as output, results, temp, data, final, test, or run"

TOP = []


def grade_case(case, config):
    run_dir = os.path.join(ITER, case, config)
    outputs = os.path.join(run_dir, "outputs")
    work = os.path.join(TMP, case, config, "work")
    if os.path.isdir(work):
        shutil.copytree(work, outputs, dirs_exist_ok=True)
    os.makedirs(outputs, exist_ok=True)
    TOP = [outputs]
    dirs = top_level_dirs(outputs)
    p1, e1, p2, e2 = check_naming(dirs)
    p3, e3 = check_readme(dirs, outputs)
    p4, e4 = CHECKS[case](outputs)
    exps = [(A1, p1, e1), (A2, p2, e2), (README_TEXT[case], p3, e3), (FOURTH[case], p4, e4)]
    expectations = [{"text": t, "passed": p, "evidence": e} for t, p, e in exps]
    passed = sum(1 for e in expectations if e["passed"])
    grading = {
        "expectations": expectations,
        "summary": {"passed": passed, "failed": len(expectations) - passed,
                    "total": len(expectations),
                    "pass_rate": round(passed / len(expectations), 2)},
    }
    with open(os.path.join(run_dir, "grading.json"), "w") as f:
        json.dump(grading, f, indent=2)
    return grading["summary"], [d for d in dirs] or ["(loose files)"]


if __name__ == "__main__":
    for case in CHECKS:
        for config in ("with_skill", "without_skill"):
            s, dirs = grade_case(case, config)
            print(f"{case:26s} {config:14s} {s['passed']}/{s['total']}  folders: {dirs}")
