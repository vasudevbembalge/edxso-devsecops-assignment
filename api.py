from flask import Flask, request, g, abort, send_from_directory
from core import db, enqueue, time, uuid, sqlite3, log
from auth import token
from threading import Lock
from collections import deque
import re

app = Flask(__name__, static_folder=None)
users = {token(i): i for i in [*range(1, 51), "ops"]}
history = deque(maxlen=10000)
lock = Lock()


@app.before_request
def edge():
    g.start = time.time()
    g.rid = uuid.uuid4().hex
    g.user = users.get(request.headers.get("Authorization", "").removeprefix("Bearer "))
    if (
        request.content_length
        or request.headers.get("Transfer-Encoding")
        or request.query_string
    ):
        abort(400)
    if request.path in ["/", "/ui.js"]:
        return
    if not g.user:
        abort(401)
    with lock:
        if sum(u == g.user and t > g.start - 10 for t, u, s, d in history) >= 25:
            abort(429)
    if request.path == "/metrics" and g.user != "ops":
        abort(403)


@app.after_request
def record(r):
    ms = round((time.time() - g.start) * 1000, 2)
    with lock:
        history.append((g.start, g.user, r.status_code, ms))
    log(
        request=g.rid,
        job=g.get("job"),
        user=g.user,
        status=r.status_code,
        ms=ms,
        route=str(request.url_rule),
    )
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Request-ID": g.rid,
            "Content-Security-Policy": "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff",
        }
    )
    return r


@app.errorhandler(sqlite3.OperationalError)
def busy(e):
    return {"error": "storage unavailable"}, 503


@app.get("/")
def home():
    return send_from_directory(".", "index.html")


@app.get("/ui.js")
def js():
    return send_from_directory(".", "ui.js")


@app.post("/api/generate")
def generate():
    k = request.headers.get("Idempotency-Key", "")
    if not re.fullmatch("[a-zA-Z0-9-]{8,64}", k):
        abort(400)
    g.job, s = enqueue(g.user, k, request.headers.get("X-Simulate") == "fail")
    return {"id": g.job}, s


@app.get("/api/jobs/<jid>")
def status(jid):
    with db() as q:
        row = q(
            "select state,attempt from jobs where id=? and owner=?", (jid, g.user)
        ).fetchone()
    if not row:
        abort(404)
    g.job = jid
    return dict(state=row[0], attempt=row[1])


@app.post("/client-error")
def signal():
    return {"recorded": True}, 502


@app.get("/metrics")
def metrics():
    with db() as q:
        counts = dict(q("select state,count(*) from jobs group by state"))
        age = time.time() - q("select coalesce(max(t),0) from pulse").fetchone()[0]
    with lock:
        rows = [(s, d) for t, u, s, d in history if t > time.time() - 60]
    n = len(rows)
    errors = sum(s >= 500 for s, d in rows)
    failed = counts.get("failed", 0)
    backlog = counts.get("queued", 0)
    alerts = []
    if errors:
        alerts.append("Request failure • check browser target and API logs")
    if age > 45:
        alerts.append("Worker silent • inspect process and leases")
    if backlog > 20:
        alerts.append("Backlog • check capacity before admitting work")
    if sum(s in [401, 403, 404] for s, d in rows) >= 3:
        alerts.append("Access denied repeatedly • review account activity")
    if any(s == 429 for s, d in rows):
        alerts.append("Rate limit reached • review automation")
    return {
        "Requests / sec": round(n / 60, 2),
        "5xx %": round(100 * errors / max(n, 1), 1),
        "Mean ms": round(sum(d for s, d in rows) / max(n, 1), 2),
        "Queued": backlog,
        "Terminal failure %": round(
            100 * failed / max(1, failed + counts.get("done", 0)), 1
        ),
        "Worker": "online" if age <= 45 else "silent",
        "alerts": alerts,
    }


if __name__ == "__main__":
    from waitress import serve
    import os

    serve(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=8000,
        threads=16,
        max_request_body_size=1024,
    )
