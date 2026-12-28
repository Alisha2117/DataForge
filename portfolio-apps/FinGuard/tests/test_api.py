import os,tempfile,unittest
from fastapi.testclient import TestClient
from app.main import app
from app.risk import assess

class RiskTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        os.environ["DB_PATH"]=self.tmp.name+"/test.db"
        self.client=TestClient(app).__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
        os.environ.pop("DB_PATH",None)
    def create(self,**changes):
        return self.client.post("/api/transactions",json={"account":"TEST-100","amount":80000,"channel":"UPI","velocity":9,"foreign":True,"new_device":True,**changes})
    def test_high_risk(self):
        r=self.create()
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["level"],"High")
        self.assertEqual(r.json()["status"],"Pending")
        self.assertGreaterEqual(len(r.json()["reasons"]),4)
    def test_normal_risk(self):
        self.assertEqual(assess(1000,2,False,False)[1],"Low")
    def test_bad_amount(self):
        self.assertEqual(self.create(amount=-1).status_code,422)
    def test_bad_velocity(self):
        self.assertEqual(self.create(velocity=0).status_code,422)
    def test_bad_channel(self):
        self.assertEqual(self.create(channel="invalid").status_code,422)
    def test_review_history(self):
        id=self.create().json()["id"]
        path="/api/transactions/"+id
        self.assertEqual(self.client.patch(path+"/review",json={"decision":"Escalated","note":"Manual review required"}).json()["status"],"Escalated")
        self.assertEqual(len(self.client.get(path+"/history").json()),1)
        self.assertEqual(self.client.patch(path+"/review",json={"decision":"Cleared","note":"Second decision"}).status_code,409)
    def test_missing_review(self):
        self.assertEqual(self.client.patch("/api/transactions/missing/review",json={"decision":"Cleared","note":"Reviewed"}).status_code,404)
    def test_export(self):
        self.create()
        r=self.client.get("/api/export")
        self.assertEqual(r.status_code,200)
        self.assertIn("TEST-100",r.text)
        self.assertIn("text/csv",r.headers["content-type"])
    def test_metrics(self):
        m=self.client.get("/api/metrics").json()
        self.assertEqual(m["total"],80)
        self.assertEqual(sum(m["levels"].values()),80)
        self.assertGreater(m["high"],0)
    def test_web(self):
        self.assertIn("FinGuard",self.client.get("/").text)
