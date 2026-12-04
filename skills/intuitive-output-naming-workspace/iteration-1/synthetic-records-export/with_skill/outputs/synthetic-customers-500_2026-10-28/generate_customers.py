#!/usr/bin/env python3
"""Generate 500 synthetic customer records for demos.

Outputs (written next to this script):
  customers_raw.json   - raw JSON dump of all 500 records; includes some
                         null emails and some duplicate emails (dirty on purpose)
  customers_clean.csv  - cleaned version: records with missing emails dropped,
                         duplicate emails removed (normalized, first occurrence kept)

Run: python3 generate_customers.py
"""
import csv
import json
import random
from pathlib import Path

SEED = 20261028  # fixed seed -> fully reproducible
N_RECORDS = 500
MISSING_EMAIL_RATE = 0.04   # ~4% of records have no email (dirty-data demo)
N_INJECTED_DUPES = 12       # records that deliberately reuse an existing email

OUT_DIR = Path(__file__).resolve().parent

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Aisha", "Omar", "Fatima",
    "Hassan", "Wei", "Mei", "Hiroshi", "Yuki", "Rajesh", "Priya", "Ana",
    "Lucas", "Sofia", "Mateo", "Lars", "Ingrid", "Pierre", "Camille",
    "Marco", "Giulia", "Noah", "Emma", "Liam", "Olivia",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Anderson", "Taylor", "Moore",
    "Martin", "Lee", "Walker", "Hall", "Young", "King", "Wright", "Lopez",
    "Hill", "Green", "Adams", "Baker", "Nakamura", "Tanaka", "Patel",
    "Sharma", "Kumar", "Chen", "Wang", "Li", "Schmidt", "Mueller",
    "Schneider", "Dubois", "Laurent", "Rossi", "Ferrari", "Silva",
    "Santos", "Nguyen",
]
# (country, weight) — weights sum to 100
COUNTRIES = [
    ("United States", 22), ("United Kingdom", 10), ("Germany", 9),
    ("France", 8), ("Canada", 7), ("Australia", 6), ("Japan", 6),
    ("India", 6), ("Brazil", 5), ("Netherlands", 4), ("Spain", 4),
    ("Mexico", 4), ("Sweden", 3), ("Singapore", 3), ("Italy", 3),
]
DOMAINS = [
    "gmail.com", "outlook.com", "yahoo.com", "icloud.com", "proton.me",
    "fastmail.com", "acmecorp.com", "bluegate.io",
]


def make_email(rng, first, last):
    handle = f"{first.lower()}.{last.lower()}"
    if rng.random() < 0.35:
        handle += str(rng.randint(1, 99))
    return f"{handle}@{rng.choice(DOMAINS)}"


def main():
    rng = random.Random(SEED)
    countries = [c for c, _ in COUNTRIES]
    weights = [w for _, w in COUNTRIES]

    records = []
    for _ in range(N_RECORDS):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        email = None if rng.random() < MISSING_EMAIL_RATE else make_email(rng, first, last)
        records.append({
            "name": f"{first} {last}",
            "email": email,
            "country": rng.choices(countries, weights=weights, k=1)[0],
            # log-normal: median ~$55, occasional big tickets up to a few $k
            "purchase_amount": round(rng.lognormvariate(4.0, 0.9), 2),
        })

    # Deliberately inject duplicate emails (realistic CRM dirt)
    with_email = [i for i, r in enumerate(records) if r["email"]]
    for target in rng.sample(with_email, N_INJECTED_DUPES):
        source = rng.choice([i for i in with_email if i != target])
        records[target]["email"] = records[source]["email"]

    raw_path = OUT_DIR / "customers_raw.json"
    raw_path.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    # Clean: drop missing emails, dedupe on normalized (lowercased) email
    seen = set()
    cleaned = []
    for r in records:
        email = (r["email"] or "").strip().lower()
        if not email or email in seen:
            continue
        seen.add(email)
        cleaned.append({**r, "email": email})

    clean_path = OUT_DIR / "customers_clean.csv"
    with clean_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["name", "email", "country", "purchase_amount"]
        )
        writer.writeheader()
        writer.writerows(cleaned)

    n_missing = sum(1 for r in records if not r["email"])
    print(f"raw records:          {len(records)}  -> {raw_path.name}")
    print(f"  missing emails:     {n_missing}")
    print(f"cleaned records:      {len(cleaned)}  -> {clean_path.name}")
    print(f"  removed (missing):  {n_missing}")
    print(f"  removed (dupes):    {len(records) - n_missing - len(cleaned)}")
    print(f"  unique emails:      {len(seen)}")


if __name__ == "__main__":
    main()
