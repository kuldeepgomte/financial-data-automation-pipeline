# Five-minute interview walkthrough

- **Problem:** A finance operations team receives daily CSV exports; manual cleaning and aggregation can create duplicate or incorrect records.
- **Workflow:** Extract a CSV → validate date/status/currency and exact decimal amounts → transform to integer paise → load into SQLite → group records using SQL → export a report.
- **Demo:** Run `python app.py --out output/demo --replay` and open the two charts. The replay should insert zero duplicates; the quality view shows the partition of the batches.
- **What is idempotence?** Reprocessing the same source leaves unique financial records unchanged. New audit rows document the replay.
- **Why store integer paise?** Avoid floating-point rounding of currency in financial storage and aggregation.
- **What happens to invalid input?** Quarantine retains the source row number, synthetic transaction ID, reason and run ID; it does not overwrite a valid historical row.
- **Why use a transaction?** It keeps the accepted records and the run counters consistent if the pipeline fails.

Before presenting, trace one row through validation and explain why the duplicate and conflict outcomes differ.
