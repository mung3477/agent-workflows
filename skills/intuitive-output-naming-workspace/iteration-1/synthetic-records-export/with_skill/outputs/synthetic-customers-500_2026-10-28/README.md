# synthetic-customers-500_2026-10-28

500 synthetic customer records (name, email, country, purchase_amount) generated
as demo/sample data. The raw dump intentionally contains dirty data — null emails
(~4%) and deliberately duplicated emails — and a cleaned CSV is provided alongside.

## Files

| File | Contents |
|---|---|
| `customers_raw.json` | Raw JSON dump: 500 records, incl. 19 with `null` email and 15 extra duplicate-email records |
| `customers_clean.csv` | Cleaned version: 466 rows; records with missing emails dropped, duplicates removed (normalized lowercase email, first occurrence kept) |
| `generate_customers.py` | Generator script (Python 3 standard library only) |

## Reproduce

```bash
python3 generate_customers.py
```

## Parameters

- Random seed: `20261028` (fixed → fully reproducible)
- Records: 500; missing-email rate: 4%; injected duplicate emails: 12 (natural
  name collisions add a few more → 15 deduplicated in total)
- Countries: 15, weighted toward the US (weights in script)
- Purchase amounts: log-normal (median ≈ $55, range ≈ $5–$5,000, rounded to cents)
- Cleaning rules: email required, lowercased/stripped, dedup keep-first

## Related

- Task: "fake customer data for demos — raw JSON dump + cleaned CSV"
- Work root: `/tmp/opencode/evals/synthetic-records-export/with_skill/work`
