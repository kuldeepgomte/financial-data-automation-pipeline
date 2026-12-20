import tempfile,unittest,csv
from pathlib import Path
from pipeline import seed,ingest,read_reports,validate
BASE=dict(transaction_id="SYN-0001",booking_date="2026-12-01",channel="UPI",currency="INR",amount="12.34",status="SETTLED")
class TestPipeline(unittest.TestCase):
    def test_amount(self):self.assertEqual(validate(BASE)[4],1234)
    def test_negative(self):
        with self.assertRaises(ValueError):validate(dict(BASE,amount="-1"))
    def test_fractional_paise(self):
        with self.assertRaises(ValueError):validate(dict(BASE,amount="12.345"))
    def test_bad_date(self):
        with self.assertRaises(ValueError):validate(dict(BASE,booking_date="2026-02-30"))
    def test_currency(self):
        with self.assertRaises(ValueError):validate(dict(BASE,currency="USD"))
    def test_bad_header(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"wrong.csv";path.write_text("other\n1\n")
            with self.assertRaises(ValueError):ingest(path,Path(d)/"test.sqlite3")
    def test_ingest_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"data.csv";db=Path(d)/"test.sqlite3";seed(path)
            a=ingest(path,db);self.assertEqual((a["input_count"],a["inserted"],a["duplicates"],a["rejected"]),(246,240,2,4))
            b=ingest(path,db);self.assertEqual((b["inserted"],b["duplicates"],b["rejected"]),(0,242,4))
            daily,channels,runs,rejects=read_reports(db)
            self.assertEqual(sum(x["transactions"] for x in daily),240);self.assertEqual(len(runs),2);self.assertEqual(len(rejects),8)
            self.assertEqual(a["sha256"],b["sha256"])
    def test_synthetic_id(self):
        with self.assertRaises(ValueError):validate(dict(BASE,transaction_id="real-transaction"))
if __name__=="__main__":unittest.main()
