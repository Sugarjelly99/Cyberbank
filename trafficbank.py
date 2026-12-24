import json, random, sys, time, urllib.request, urllib.error

URL = "http://127.0.0.1:8000/login"   # your own local bank only

def login(username, password):
    body = json.dumps({"username": username, "password": password}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

if len(sys.argv) > 1 and sys.argv[1] == "attack":
    for i in range(30):
        print("attack", login("alice", f"guess{i}"))
        time.sleep(0.1)
else:
    for i in range(10):
        print("normal", login("alice", "alice123"))
        time.sleep(random.uniform(1, 3))