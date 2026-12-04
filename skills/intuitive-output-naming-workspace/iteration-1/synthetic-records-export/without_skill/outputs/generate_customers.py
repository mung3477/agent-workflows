#!/usr/bin/env python3
"""Generate 500 synthetic customer records and a cleaned CSV version.

Outputs (relative to this script's directory):
  data/customers_raw.json  -- raw dump of all 500 records (some emails missing)
  data/customers_clean.csv -- cleaned records: no missing emails, no duplicate emails

The raw data intentionally contains a small share of missing emails and
duplicate emails so the cleaning step has something to remove.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

random.seed(20261028)

FIRST_NAMES = [
    "Alice", "Amara", "Ana", "Andrei", "Anika", "Aria", "Arjun", "Beatriz",
    "Benjamin", "Camila", "Carlos", "Chen", "Chloe", "Daniel", "Darius",
    "Elena", "Emeka", "Emma", "Farid", "Fatima", "Fiona", "Gabriel", "Hana",
    "Hiroshi", "Ines", "Ivan", "Jasmine", "Jonas", "Kavya", "Kenji",
    "Lars", "Leila", "Liam", "Lucia", "Mateo", "Mei", "Noah", "Olga",
    "Omar", "Priya", "Rafael", "Rosa", "Samuel", "Sofia", "Tara", "Tomas",
    "Yara", "Yusuf",
]

LAST_NAMES = [
    "Almeida", "Andersson", "Bauer", "Bennett", "Bianchi", "Brooks", "Carver",
    "Chatterjee", "Costa", "Dahl", "Devereux", "Duarte", "Eriksen", "Ferrari",
    "Fischer", "Garcia", "Haas", "Haddad", "Hansen", "Hoffman", "Ibrahim",
    "Ivanov", "Jensen", "Kapoor", "Keller", "Kim", "Kowalski", "Lindqvist",
    "Machado", "Meyer", "Moreau", "Nakamura", "Novak", "Okafor", "Patel",
    "Petrov", "Quinn", "Reyes", "Rossi", "Santos", "Silva", "Tanaka",
    "Torres", "Ueda", "Vasquez", "Weber", "Yilmaz", "Zhang",
]

# (country, weight) -- weights roughly reflect a global-ish customer mix.
COUNTRIES = [
    ("United States", 22), ("Germany", 10), ("United Kingdom", 9),
    ("France", 8), ("Brazil", 7), ("India", 7), ("Japan", 6),
    ("Canada", 6), ("Australia", 5), ("Netherlands", 4), ("Spain", 4),
    ("Italy", 3), ("Mexico", 3), ("Sweden", 2), ("Poland", 2),
    ("South Africa", 2), ("Singapore", 1), ("South Korea", 1),
]
COUNTRY_NAMES = [c for c, _ in COUNTRIES]
COUNTRY_WEIGHTS = [w for _, w in COUNTRIES]

DOMAINS = ["example.com", "example.net", "example.org", "mail.example.com"]

N_RECORDS = 500
P_MISSING_EMAIL = 0.025   # ~2.5% of records have no email at all
P_DUPLICATE_EMAIL = 0.05  # ~5% of records reuse an earlier record's email


def make_email(first: str, last: str) -> str:
    return f"{first.lower()}.{last.lower()}{random.randint(1, 999)}@{random.choice(DOMAINS)}"


def generate_records(n: int):
    records = []
    emails_so_far = []
    for _ in range(n):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        email = None
        if random.random() >= P_MISSING_EMAIL:
            if emails_so_far and random.random() < P_DUPLICATE_EMAIL:
                email = random.choice(emails_so_far)  # deliberate duplicate
            else:
                email = make_email(first, last)
                emails_so_far.append(email)
        records.append({
            "name": f"{first} {last}",
            "email": email,
            "country": random.choices(COUNTRY_NAMES, weights=COUNTRY_WEIGHTS, k=1)[0],
            "purchase_amount": round(random.uniform(4.99, 2499.99), 2),
        })
    return records


def clean_records(records):
    """Drop records without an email, then drop duplicate emails (first wins).

    Duplicate detection is case-insensitive.
    """
    seen = set()
    cleaned = []
    missing_email = 0
    duplicates = 0
    for rec in records:
        email = rec.get("email")
        if email is None or not str(email).strip():
            missing_email += 1
            continue
        key = email.strip().lower()
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        cleaned.append({**rec, "email": email.strip()})
    return cleaned, missing_email, duplicates


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    out_dir = base_dir / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw = generate_records(N_RECORDS)
    raw_path = out_dir / "customers_raw.json"
    raw_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    cleaned, missing_email, duplicates = clean_records(raw)
    clean_path = out_dir / "customers_clean.csv"
    with clean_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["name", "email", "country", "purchase_amount"])
        writer.writeheader()
        writer.writerows(cleaned)

    print(f"raw records:            {len(raw)}  -> data/customers_raw.json")
    print(f"removed (missing email): {missing_email}")
    print(f"removed (duplicate):     {duplicates}")
    print(f"cleaned records:        {len(cleaned)}  -> data/customers_clean.csv")


if __name__ == "__main__":
    main()
