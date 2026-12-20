# Financial data automation pipeline

A small ETL portfolio demonstration for financial technology and operations roles. Ingest deterministic synthetic payment files, validate and normalize rows, deduplicate exact repeats, quarantine conflicting/invalid rows, and produce daily volume and control reports.

![Actual generated operational dashboard](docs/dashboard.png)

![Actual generated data-quality dashboard](docs/data-quality.png)

[Data quality and run audit](docs/data-quality.png) · [Daily report](docs/daily_report.csv) · [Channel report](docs/channel_report.csv) · [Run log](docs/run_log.csv) · [Quarantine](docs/quarantine.csv)

## Start

Python 3.10+:

```sh
pip install -r requirements.txt
python app.py --replay
python -m unittest -v
python -m http.server 8000 --bind 127.0.0.1 --directory output
```

Open http://localhost:8000 or open `output/index.html`. The screenshots above show actual dashboard exports for the sample and its exact replay. The first run inserts 240 unique records, skips two duplicates and records four rejects from the 246-row input; the replay inserts zero, skips 242 duplicates and records the same four rejects.

## Architecture

```mermaid
flowchart LR
  A[CSV] --> B[Validate and normalize]
  B --> C{Transaction ID exists?}
  C -->|No| D[(SQLite)]
  C -->|Exact repeat| E[Skip duplicate]
  C -->|Conflicting ID| F[Quarantine]
  B -->|Invalid| F
  D --> G[SQL group-by reports]
  E --> H[Run audit]
  F --> H
  G --> I[CSV, JSON and dashboards]
  H --> I
```

- `pipeline.py`: validates fields, parses INR amounts into integer paise, writes unique transactions, logs run outcomes and SHA-256 of the source file.
- `app.py`: reads aggregate reports using SQL and exports daily and channel CSVs, run log, quarantined rows, a dashboard and local HTML report.
- `data/payments.csv`: reproducible example file with exact duplicates, a conflicting transaction ID, invalid amount, bad date and unsupported currency.
- Each run satisfies the control identity **input rows = inserted + duplicates + rejected**. A transaction encloses writes to records and audit tables. Re-running the same file never duplicates financial records.

Use `python app.py --out output/new --replay` for a fresh independent demo; use `--db path/to/demo.sqlite3` for a specific database. `--generate` replaces the input with a fresh deterministic synthetic CSV. Never use real financial records.

## Limitations

Local single-process teaching pipeline, not production banking infrastructure. Only INR and three synthetic channels are supported; existing IDs cannot be corrected automatically. Repeated defects are logged on each run. No external APIs, scheduling, authentication, data encryption, live settlements or regulatory reports. Real production deployment would require these controls and immutable raw input storage.

See [Interview walkthrough](docs/interview.md).
