"""CSV → validated SQLite records + transactional run audit; synthetic data only."""
import csv, hashlib, sqlite3, random, datetime as dt, json
from decimal import Decimal, InvalidOperation
from pathlib import Path
FIELDS=["transaction_id","booking_date","channel","currency","amount","status"]
CHANNELS=("CARD","UPI","TRANSFER");STATUSES=("SETTLED","PENDING","REVERSED")
def seed(path):
    rng=random.Random(2026); rows=[]
    for i in range(240):
        rows.append(dict(transaction_id=f"SYN-{i+1:04}",booking_date=str(dt.date(2026,12,1)+dt.timedelta(days=i%14)),
                         channel=rng.choice(CHANNELS),currency="INR",amount=f"{rng.randrange(10000,2000000)/100:.2f}",
                         status=rng.choices(STATUSES,[87,9,4])[0]))
    rows += [rows[0].copy(),rows[1].copy(),dict(rows[2],amount="999.99"),dict(rows[3],transaction_id="SYN-0241",amount="-5.00"),
             dict(rows[4],transaction_id="SYN-0242",booking_date="2026-02-30"),dict(rows[5],transaction_id="SYN-0243",currency="USD")]
    with Path(path).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
def validate(raw):
    key=raw.get("transaction_id","")
    if not key.startswith("SYN-") or not key[4:].isdigit():raise ValueError("Synthetic transaction ID required")
    try:date=dt.date.fromisoformat(raw["booking_date"]).isoformat()
    except (KeyError,TypeError,ValueError):raise ValueError("Invalid booking date") from None
    if raw.get("channel") not in CHANNELS:raise ValueError("Unknown channel")
    if raw.get("currency")!="INR":raise ValueError("Currency must be INR")
    if raw.get("status") not in STATUSES:raise ValueError("Invalid status")
    try:
        v=Decimal(raw["amount"])
        if not v.is_finite() or v<=0 or v>Decimal("1000000000") or v*100!=(v*100).to_integral_value():raise ValueError
        cents=int(v*100)
    except (KeyError,TypeError,InvalidOperation,ValueError):raise ValueError("Invalid amount; use positive INR with ≤2 decimals") from None
    return key,date,raw["channel"],raw["currency"],cents,raw["status"]
def schema(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY,booking_date TEXT NOT NULL,channel TEXT NOT NULL,currency TEXT NOT NULL,amount_paise INTEGER NOT NULL,status TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,source TEXT NOT NULL,sha256 TEXT NOT NULL,run_at TEXT NOT NULL,
      input_count INTEGER NOT NULL,inserted INTEGER NOT NULL,duplicates INTEGER NOT NULL,rejected INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS rejects(run_id INTEGER NOT NULL,row_number INTEGER NOT NULL,transaction_id TEXT,reason TEXT NOT NULL,
      FOREIGN KEY(run_id) REFERENCES runs(id));
    """)
def ingest(path,db):
    path=Path(path);digest=hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or not set(FIELDS)<=set(reader.fieldnames):raise ValueError("Required columns missing")
        records=list(reader)
    con=sqlite3.connect(db);con.execute("PRAGMA foreign_keys=ON");schema(con)
    inserted=duplicates=rejected=0;errors=[]
    try:
        # Explicit transaction makes data and audit outcomes atomic.
        con.execute("BEGIN IMMEDIATE")
        run_id=con.execute("INSERT INTO runs(source,sha256,run_at,input_count,inserted,duplicates,rejected) VALUES(?,?,?,?,0,0,0)",
                           (path.name,digest,dt.datetime.now(dt.timezone.utc).isoformat(),len(records))).lastrowid
        for lineno,raw in enumerate(records,2):
            try:
                z=validate(raw)
                old=con.execute("SELECT id,booking_date,channel,currency,amount_paise,status FROM transactions WHERE id=?",(z[0],)).fetchone()
                if old is not None:
                    if tuple(old)==z:duplicates+=1;continue
                    raise ValueError("Conflicting transaction ID")
                con.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?)",z);inserted+=1
            except ValueError as e:
                rejected+=1;errors.append(dict(run_id=run_id,row_number=lineno,transaction_id=raw.get("transaction_id",""),reason=str(e)))
                con.execute("INSERT INTO rejects VALUES(?,?,?,?)",(run_id,lineno,raw.get("transaction_id",""),str(e)))
        con.execute("UPDATE runs SET inserted=?,duplicates=?,rejected=? WHERE id=?",(inserted,duplicates,rejected,run_id))
        assert len(records)==inserted+duplicates+rejected
        con.commit()
        return dict(run_id=run_id,input_count=len(records),inserted=inserted,duplicates=duplicates,rejected=rejected,sha256=digest,source=path.name)
    except Exception:
        con.rollback();raise
    finally:con.close()
def read_reports(db):
    con=sqlite3.connect(db);con.row_factory=sqlite3.Row
    try:
        daily=[dict(r) for r in con.execute("""SELECT booking_date AS date,COUNT(*) AS transactions,
            SUM(CASE WHEN status='SETTLED' THEN amount_paise ELSE 0 END) AS settled_paise
            FROM transactions GROUP BY booking_date ORDER BY booking_date""")]
        channels=[dict(r) for r in con.execute("""SELECT channel,COUNT(*) AS transactions,
            SUM(CASE WHEN status='SETTLED' THEN amount_paise ELSE 0 END) AS settled_paise
            FROM transactions GROUP BY channel ORDER BY channel""")]
        runs=[dict(r) for r in con.execute("SELECT * FROM runs ORDER BY id")]
        rejects=[dict(r) for r in con.execute("SELECT * FROM rejects ORDER BY run_id,row_number")]
        return daily,channels,runs,rejects
    finally:con.close()
