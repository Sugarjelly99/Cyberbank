import sqlite3
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field

DB = Path(__file__).with_name("bank.db")
KEYS = {8001: "demo-primary-key", 8002: "demo-backup-key"}   # demo values only
app = FastAPI(title="CyberBank Payments")

def connect():
    return sqlite3.connect(DB, timeout=10)

def setup():
    with connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS accounts (user TEXT PRIMARY KEY, balance INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS payments (id TEXT PRIMARY KEY, sender TEXT, receiver TEXT, amount INTEGER)")
        db.execute("INSERT OR IGNORE INTO accounts VALUES ('alice', 5000), ('bob', 3000)")

def get_balance(user):
    with connect() as db:
        return db.execute("SELECT balance FROM accounts WHERE user=?", (user,)).fetchone()[0]

setup()

class Transfer(BaseModel):
    payment_id: str
    sender: str
    to: str
    amount: int = Field(gt=0)

@app.post("/transfer")
def transfer(t: Transfer, request: Request, key: str = Header()):
    if key != KEYS.get(request.scope["server"][1]):
        raise HTTPException(403, "Not allowed")
    db = connect()
    try:
        with db:   # all changes succeed together, or none do
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM payments WHERE id=?", (t.payment_id,)).fetchone():
                return {"status": "already processed"}
            if t.to == t.sender or not db.execute("SELECT 1 FROM accounts WHERE user=?", (t.to,)).fetchone():
                raise HTTPException(400, "Invalid recipient")
            paid = db.execute("UPDATE accounts SET balance=balance-? WHERE user=? AND balance>=?",
                              (t.amount, t.sender, t.amount))
            if paid.rowcount == 0:
                raise HTTPException(400, "Insufficient funds")
            db.execute("UPDATE accounts SET balance=balance+? WHERE user=?", (t.amount, t.to))
            db.execute("INSERT INTO payments VALUES (?,?,?,?)", (t.payment_id, t.sender, t.to, t.amount))
        return {"status": "paid"}
    finally:
        db.close()