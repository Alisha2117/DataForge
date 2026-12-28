import os, tempfile, unittest
from fastapi.testclient import TestClient
from app.main import app, SLA
from app.classifier import classify

class TicketTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        os.environ["DB_PATH"]=self.tmp.name+"/test.db"
        self.client=TestClient(app).__enter__()
        self.agent=self.login("agent")
        self.requester=self.login("requester")
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
        os.environ.pop("DB_PATH",None)
    def login(self,name):
        r=self.client.post("/api/login",json={"username":name,"password":"demo-pass-2027"})
        self.assertEqual(r.status_code,200)
        return {"Authorization":"Bearer "+r.json()["token"]}
    def create(self):
        return self.client.post("/api/tickets",headers=self.requester,json={"title":"Password reset","description":"Cannot login to account","priority":"High"})
    def test_auth(self):
        self.assertEqual(self.client.get("/api/tickets").status_code,401)
        self.assertEqual(self.client.post("/api/login",json={"username":"agent","password":"wrong"}).status_code,401)
    def test_classification(self):
        self.assertEqual(classify("password reset account locked")[0],"Access")
        self.assertEqual(classify("printer paper jam")[0],"Hardware")
    def test_create(self):
        r=self.create()
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["category"],"Access")
        self.assertEqual(r.json()["status"],"Open")
        self.assertEqual(SLA["High"],8)
    def test_bad_input(self):
        self.assertEqual(self.client.post("/api/tickets",headers=self.agent,json={"title":"x","description":"x","priority":"Medium"}).status_code,422)
    def test_permissions(self):
        id=self.create().json()["id"]
        self.assertEqual(self.client.patch("/api/tickets/"+id,headers=self.requester,json={"status":"In progress"}).status_code,403)
    def test_transition_audit(self):
        id=self.create().json()["id"]
        path="/api/tickets/"+id
        self.assertEqual(self.client.patch(path,headers=self.agent,json={"status":"Resolved"}).status_code,409)
        self.assertEqual(self.client.patch(path,headers=self.agent,json={"status":"In progress","assignee":"agent"}).status_code,200)
        self.assertEqual(self.client.patch(path,headers=self.agent,json={"status":"Resolved"}).json()["status"],"Resolved")
        self.assertEqual(len(self.client.get(path+"/audit",headers=self.agent).json()),3)
    def test_metrics_and_logout(self):
        m=self.client.get("/api/metrics",headers=self.agent).json()
        self.assertEqual(m["total"],4)
        self.assertGreaterEqual(m["breached"],1)
        self.client.post("/api/logout",headers=self.agent)
        self.assertEqual(self.client.get("/api/tickets",headers=self.agent).status_code,401)
    def test_missing(self):
        self.assertEqual(self.client.patch("/api/tickets/missing",headers=self.agent,json={"status":"Open"}).status_code,404)
    def test_web(self):
        self.assertIn("ResolvIT",self.client.get("/").text)
