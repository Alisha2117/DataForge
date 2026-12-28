from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hashlib, hmac, secrets, uuid, os
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import connection, execute, records
from .classifier import classify

SLA = {"Low": 72, "Medium": 24, "High": 8, "Critical": 2}
ROLES = {"requester", "agent", "admin"}
TRANSITIONS = {"Open": {"In progress"}, "In progress": {"Resolved", "Open"}, "Resolved": {"Open"}}

def now():
    return datetime.now(timezone.utc)

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 150_000).hex()

def init():
    with connection() as c:
        execute(c, """CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, salt TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL)""")
        execute(c, """CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users(username), expires TEXT NOT NULL)""")
        execute(c, """CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL, confidence REAL NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL, requester TEXT NOT NULL REFERENCES users(username), assignee TEXT, created TEXT NOT NULL, due TEXT NOT NULL, resolved TEXT)""")
        execute(c, """CREATE TABLE IF NOT EXISTS audit (id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets(id), actor TEXT NOT NULL, event TEXT NOT NULL, created TEXT NOT NULL)""")
        if not records(c,"SELECT username FROM users"):
            for name,role in [("requester","requester"),("agent","agent"),("admin","admin")]:
                salt = secrets.token_hex(16)
                execute(c,"INSERT INTO users VALUES (?,?,?,?)",(name,salt,password_hash(os.getenv("DEMO_PASSWORD","demo-pass-2027"),salt),role))
            for title,desc,priority,age in [("VPN connection keeps dropping","Office wifi connection dropping","High",10),("Reset Microsoft account","Password reset account locked","Medium",3),("Printer paper jam","Printer paper jam cannot print","Low",12),("Application freezes","Spreadsheet application freezes","Medium",2)]:
                create_ticket(c, TicketIn(title=title,description=desc,priority=priority),"requester",now()-timedelta(hours=age))

def audit(c,id,actor,event):
    execute(c,"INSERT INTO audit VALUES (?,?,?,?,?)",(uuid.uuid4().hex,id,actor,event,now().isoformat()))

def create_ticket(c,data,username,created=None):
    created=created or now()
    category,confidence=classify(data.title+" "+data.description)
    id=uuid.uuid4().hex[:12]
    execute(c,"INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(id,data.title,data.description,category,confidence,data.priority,"Open",username,None,created.isoformat(),(created+timedelta(hours=SLA[data.priority])).isoformat(),None))
    audit(c,id,username,"Ticket created")
    return records(c,"SELECT * FROM tickets WHERE id=?",(id,))[0]

@asynccontextmanager
async def lifespan(app):
    init()
    yield
app=FastAPI(title="ResolvIT API",version="1.0",lifespan=lifespan)

class Login(BaseModel):
    username: str
    password: str
class TicketIn(BaseModel):
    title: str=Field(min_length=4,max_length=120)
    description: str=Field(min_length=5,max_length=2000)
    priority: Literal["Low","Medium","High","Critical"]="Medium"
class TicketUpdate(BaseModel):
    status: Literal["Open","In progress","Resolved"]|None=None
    assignee: Literal["agent","admin"]|None=None
    category: Literal["Access","Hardware","Network","Software"]|None=None
def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def actor(authorization: str|None=Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Sign in required")
    with connection() as c:
        rows=records(c,"SELECT users.username,users.role FROM sessions JOIN users ON users.username=sessions.username WHERE token_hash=? AND expires>?",(token_hash(authorization[7:]),now().isoformat()))
    if not rows: raise HTTPException(401,"Invalid or expired session")
    return rows[0]
@app.post("/api/login")
def login(data: Login):
    with connection() as c:
        rows=records(c,"SELECT * FROM users WHERE username=?",(data.username,))
        if not rows or not hmac.compare_digest(rows[0]["password_hash"],password_hash(data.password,rows[0]["salt"])):
            raise HTTPException(401,"Invalid credentials")
        token=secrets.token_urlsafe(32)
        execute(c,"DELETE FROM sessions WHERE expires<=?",(now().isoformat(),))
        execute(c,"INSERT INTO sessions VALUES (?,?,?)",(token_hash(token),data.username,(now()+timedelta(hours=8)).isoformat()))
        return {"token":token,"username":data.username,"role":rows[0]["role"]}
@app.post("/api/logout")
def logout(authorization: str=Header(),u=Depends(actor)):
    with connection() as c: execute(c,"DELETE FROM sessions WHERE token_hash=?",(token_hash(authorization[7:]),))
    return {"ok":True}
def visible(c,u):
    return records(c,"SELECT * FROM tickets WHERE requester=? ORDER BY created DESC",(u["username"],)) if u["role"]=="requester" else records(c,"SELECT * FROM tickets ORDER BY created DESC")
def with_sla(t):
    t["breached"]=datetime.fromisoformat(t["resolved"] or now().isoformat())>datetime.fromisoformat(t["due"])
    return t
@app.get("/api/tickets")
def tickets(u=Depends(actor)):
    with connection() as c: return [with_sla(t) for t in visible(c,u)]
@app.post("/api/tickets",status_code=201)
def new_ticket(data: TicketIn,u=Depends(actor)):
    with connection() as c: return with_sla(create_ticket(c,data,u["username"]))
@app.patch("/api/tickets/{id}")
def update_ticket(id:str,data:TicketUpdate,u=Depends(actor)):
    if u["role"]=="requester": raise HTTPException(403,"Agent access required")
    with connection() as c:
        rows=records(c,"SELECT * FROM tickets WHERE id=?",(id,))
        if not rows: raise HTTPException(404,"Ticket not found")
        t=rows[0]
        if data.status and data.status!=t["status"] and data.status not in TRANSITIONS[t["status"]]: raise HTTPException(409,"Invalid status transition")
        status=data.status or t["status"]
        if status=="Resolved" and not (data.assignee or t["assignee"]): raise HTTPException(409,"Assign ticket before resolving")
        resolved=(t["resolved"] or now().isoformat()) if status=="Resolved" else None
        execute(c,"UPDATE tickets SET status=?,assignee=?,category=?,resolved=? WHERE id=?",(status,data.assignee or t["assignee"],data.category or t["category"],resolved,id))
        audit(c,id,u["username"],f"Updated: {data.model_dump(exclude_none=True)}")
        return with_sla(records(c,"SELECT * FROM tickets WHERE id=?",(id,))[0])
@app.get("/api/tickets/{id}/audit")
def history(id:str,u=Depends(actor)):
    with connection() as c:
        if id not in {t["id"] for t in visible(c,u)}: raise HTTPException(404,"Ticket not found")
        return records(c,"SELECT * FROM audit WHERE ticket_id=? ORDER BY created",(id,))
@app.get("/api/metrics")
def metrics(u=Depends(actor)):
    with connection() as c: ts=[with_sla(t) for t in visible(c,u)]
    return {"total":len(ts),"open":sum(t["status"]!="Resolved" for t in ts),"resolved":sum(t["status"]=="Resolved" for t in ts),"breached":sum(t["breached"] for t in ts),"categories":{k:sum(t["category"]==k for t in ts) for k in ["Access","Hardware","Network","Software"]}}
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1]/"web",html=True),name="web")
