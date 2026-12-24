import json, secrets, time, urllib.request, urllib.error
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field
from payment import KEYS, get_balance

app = FastAPI(title="CyberBank")

USERS = {"alice": "alice123", "bob": "bob123"}   # fake demo data only
ADMIN_KEY = "demo-admin-key"                     # demo value only
SESSIONS = {}
FAILED = {}
STATE = {"active": 8001, "primary": "healthy"}

class Login(BaseModel):
    username: str
    password: str

class Payment(BaseModel):
    to: str
    amount: int = Field(gt=0)
    payment_id: str = Field(default_factory=lambda: secrets.token_hex(8))

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    entry = {"time": start, "ip": request.client.host, "method": request.method,
             "path": request.url.path, "status": response.status_code,
             "duration_ms": round((time.time() - start) * 1000, 2)}
    with open("traffic.log", "a") as f:
        f.write(json.dumps(entry) + "\n")
    return response

def current_user(token):
    if token not in SESSIONS:
        raise HTTPException(401, "Not logged in")
    return SESSIONS[token]

@app.post("/login")
def login(data: Login, request: Request):
    key = (request.client.host, data.username)
    now = time.time()
    recent = [t for t in FAILED.get(key, []) if now - t < 60]
    if len(recent) >= 5:
        print("BLOCKED brute force:", key)
        raise HTTPException(429, "Too many attempts, try again later")
    if USERS.get(data.username) != data.password:
        FAILED[key] = recent + [now]
        raise HTTPException(401, "Wrong username or password")
    FAILED.pop(key, None)
    token = secrets.token_hex(16)
    SESSIONS[token] = data.username
    return {"token": token}

@app.get("/balance")
def balance(token: str = Header()):
    return {"balance": get_balance(current_user(token))}

def send(port, body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/transfer", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "key": KEYS[port]})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

@app.post("/pay")
def pay(payment: Payment, token: str = Header()):
    body = {**payment.model_dump(), "sender": current_user(token)}
    port = STATE["active"]
    try:
        try:
            result = send(port, body)
        except urllib.error.HTTPError:
            raise
        except OSError:   # primary unreachable: retry on backup with the same payment ID
            if port != 8001:
                raise HTTPException(503, "Payments unavailable")
            STATE.update(active=8002, primary="down")
            port = 8002
            result = send(port, body)
    except urllib.error.HTTPError as e:
        raise HTTPException(e.code, json.load(e).get("detail"))
    except OSError:
        raise HTTPException(503, "Payments unavailable")
    return {**result, "served_by": "primary" if port == 8001 else "backup",
            "payment_id": payment.payment_id}

def check_admin(admin_key):
    if admin_key != ADMIN_KEY:
        raise HTTPException(403, "Admins only")

@app.get("/status")
def status():
    return STATE

@app.post("/admin/compromise")
def compromise(admin_key: str = Header()):
    check_admin(admin_key)
    STATE.update(active=8002, primary="isolated")
    return STATE

@app.post("/admin/recover")
def recover(admin_key: str = Header()):
    check_admin(admin_key)
    STATE.update(active=8001, primary="healthy")
    return STATE