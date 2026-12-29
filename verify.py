import os, secrets, tempfile

tmp = tempfile.TemporaryDirectory()
os.environ.update(SECRET=secrets.token_hex(), DB=tmp.name + "/test.db")
from api import app, history
from auth import token
from core import claim, finish, db, enqueue
from collections import Counter
from flask import Flask


def headers(i):
    return {"Authorization": "Bearer " + token(i), "Idempotency-Key": "example-1"}


c = app.test_client()
a, b = headers(1), headers(2)
assert c.post("/api/generate").status_code == 401
job = c.post("/api/generate", headers=a).json["id"]
assert c.post("/api/generate", headers=a).json["id"] == job
url = "/api/jobs/" + job
assert c.get(url, headers=a).status_code == 200
assert c.get(url, headers=b).status_code == 404
assert c.get("/metrics", headers=b).status_code == 403
assert c.get("/studio.db", headers=a).status_code == 404
print("PASS authentication, replay, owner, operator, storage")
# In-memory, synthetic control comparison only. No listening socket.
base = Flask("fixture")


@base.get("/sample")
def sample():
    return "fictional sample"


before = base.test_client()
for label, client, path in [
    ("before fixture", before, "/sample"),
    ("after studio", c, url),
]:
    history.clear()
    responses = [client.get(path, headers=a) for _ in range(30)]
    print(
        label,
        Counter(r.status_code for r in responses),
        "frame protection",
        "frame-ancestors 'none'"
        in responses[0].headers.get("Content-Security-Policy", ""),
    )
assert responses[-1].status_code == 429
assert "frame-ancestors 'none'" in responses[0].headers["Content-Security-Policy"]
j, n, f = claim()
with db(True) as q:
    q("update jobs set lease=0")
claim()
finish(j, n, False)
with db() as q:
    assert q("select state from jobs").fetchone() == ("running",)
finish(j, 2, False)
finish(j, 2, False)
enqueue(1, "failure", True)
for _ in range(3):
    finish(*claim())
for i in range(4):
    assert enqueue(1, str(i))[1] == 202
assert enqueue(1, "over")[1] == 402
with db() as q:
    assert dict(q("select state,count(*) from jobs group by state")) == {
        "failed": 1,
        "done": 1,
        "queued": 4,
    }
print(
    "PASS lease expiry, stale completion, repeated success, terminal failure, release and credit limit"
)
