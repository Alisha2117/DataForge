from contextlib import asynccontextmanager
from datetime import datetime, timezone
import csv, io, json, random, uuid
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import connection, execute, records
from .risk import assess

class Transaction(BaseModel):
    account: str=Field(min_length=3,max_length=32,pattern=r"^[A-Za-z0-9-]+$")
    amount: float=Field(gt=0,le=10000000,allow_inf_nan=False)
    channel: Literal["UPI","Card","Transfer","ATM"]
    velocity: int=Field(ge=1,le=100)
    foreign: bool=False
    new_device: bool=False
class Review(BaseModel):
    decision: Literal["Cleared","Escalated"]
    note: str=Field(min_length=3,max_length=500)

def stamp(): return datetime.now(timezone.utc).isoformat()
def decode(row):
    row["reasons"]=json.loads(row["reasons"])
    row["foreign"]=bool(row["foreign"])
    row["new_device"]=bool(row["new_device"])
    row["anomaly"]=bool(row["anomaly"])
    return row
def insert(c,t):
    score,level,reasons,anomaly=assess(t.amount,t.velocity,t.foreign,t.new_device)
    id=uuid.uuid4().hex[:12]
    execute(c,"INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(id,t.account,round(t.amount,2),t.channel,t.velocity,int(t.foreign),int(t.new_device),score,level,json.dumps(reasons),int(anomaly),"Pending" if level!="Low" else "Not required",None,stamp(),None))
    return decode(records(c,"SELECT * FROM transactions WHERE id=?",(id,))[0])
def init():
    with connection() as c:
        execute(c,"""CREATE TABLE IF NOT EXISTS transactions (id TEXT PRIMARY KEY, account TEXT NOT NULL, amount REAL NOT NULL, channel TEXT NOT NULL, velocity INTEGER NOT NULL, "foreign" INTEGER NOT NULL, new_device INTEGER NOT NULL, score INTEGER NOT NULL, level TEXT NOT NULL, reasons TEXT NOT NULL, anomaly INTEGER NOT NULL, status TEXT NOT NULL, note TEXT, created TEXT NOT NULL, reviewed TEXT)""")
        execute(c,"""CREATE TABLE IF NOT EXISTS review_log (id TEXT PRIMARY KEY, transaction_id TEXT NOT NULL REFERENCES transactions(id), decision TEXT NOT NULL, note TEXT NOT NULL, created TEXT NOT NULL)""")
        if not records(c,"SELECT id FROM transactions LIMIT 1"):
            rng=random.Random(24)
            for i in range(80):
                unusual=i%9==0
                insert(c,Transaction(account=f"DEMO-{rng.randint(100,120)}",amount=rng.randint(50000,140000) if unusual else rng.randint(100,5000),channel=rng.choice(["UPI","Card","Transfer","ATM"]),velocity=rng.randint(6,12) if unusual else rng.randint(1,4),foreign=unusual and i%2==0,new_device=unusual))
@asynccontextmanager
async def lifespan(app):
    init()
    yield
app=FastAPI(title="FinGuard API",version="1.0",lifespan=lifespan)
@app.post("/api/transactions",status_code=201)
def create(t:Transaction):
    with connection() as c: return insert(c,t)
@app.get("/api/transactions")
def transactions():
    with connection() as c: return [decode(t) for t in records(c,"SELECT * FROM transactions ORDER BY created DESC")]
@app.patch("/api/transactions/{id}/review")
def review(id:str,r:Review):
    with connection() as c:
        row=records(c,"SELECT status FROM transactions WHERE id=?",(id,))
        if not row: raise HTTPException(404,"Transaction not found")
        if row[0]["status"]!="Pending": raise HTTPException(409,"Only pending alerts can be reviewed")
        changed=execute(c,"UPDATE transactions SET status=?,note=?,reviewed=? WHERE id=? AND status='Pending'",(r.decision,r.note,stamp(),id))
        if changed.rowcount!=1: raise HTTPException(409,"Already reviewed")
        execute(c,"INSERT INTO review_log VALUES (?,?,?,?,?)",(uuid.uuid4().hex,id,r.decision,r.note,stamp()))
        return decode(records(c,"SELECT * FROM transactions WHERE id=?",(id,))[0])
@app.get("/api/transactions/{id}/history")
def history(id:str):
    with connection() as c:
        if not records(c,"SELECT id FROM transactions WHERE id=?",(id,)): raise HTTPException(404,"Transaction not found")
        return records(c,"SELECT * FROM review_log WHERE transaction_id=? ORDER BY created",(id,))
@app.get("/api/metrics")
def metrics():
    ts=transactions()
    return {"total":len(ts),"volume":round(sum(t["amount"] for t in ts),2),"high":sum(t["level"]=="High" for t in ts),"pending":sum(t["status"]=="Pending" for t in ts),"levels":{k:sum(t["level"]==k for t in ts) for k in ["Low","Medium","High"]}}
@app.get("/api/export")
def export():
    buf=io.StringIO()
    fields=["id","account","amount","channel","velocity","foreign","new_device","score","level","anomaly","status","created","reviewed"]
    writer=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore")
    writer.writeheader(); writer.writerows(transactions())
    return Response(buf.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=transactions.csv"})
app.mount("/",StaticFiles(directory=Path(__file__).resolve().parents[1]/"web",html=True),name="web")
