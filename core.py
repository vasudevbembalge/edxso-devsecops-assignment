import os, sqlite3, time, json, uuid
from contextlib import contextmanager

os.umask(0o077)
path = os.getenv("DB", "studio.db")


def log(**kw):
    print(json.dumps(dict(ts=time.time(), **kw)), flush=True)


@contextmanager
def db(write=False):
    c = sqlite3.connect(path, timeout=float(os.getenv("LOCK_WAIT", "10")))
    try:
        if write:
            c.execute("begin immediate")
        yield c.execute
        c.commit()
    finally:
        c.close()


with db() as q:
    q("pragma journal_mode=WAL")
    q(
        "create table if not exists jobs(id text primary key,owner text,k text,state text,attempt int,lease real,fail int,unique(owner,k))"
    )
    q("create table if not exists pulse(id integer primary key,t real)")


def enqueue(owner, key, fail=False):
    with db(True) as q:
        old = q(
            "select id,fail from jobs where owner=? and k=?", (owner, key)
        ).fetchone()
        if old:
            return (old[0], 202 if old[1] == fail else 409)
        if (
            q(
                "select count(*) from jobs where owner=? and state!='failed'", (owner,)
            ).fetchone()[0]
            >= 5
        ):
            return None, 402
        jid = uuid.uuid4().hex
        q("insert into jobs values(?,?,?,'queued',0,0,?)", (jid, owner, key, fail))
        return jid, 202


def claim():
    with db(True) as q:
        now = time.time()
        q("insert or replace into pulse values(1,?)", (now,))
        q(
            "update jobs set state=case when attempt>=3 then 'failed' else 'queued' end where state='running' and lease<?",
            (now,),
        )
        row = q(
            "select id,attempt,fail from jobs where state='queued' order by rowid limit 1"
        ).fetchone()
        if row:
            j, a, f = row
            q(
                "update jobs set state='running',attempt=attempt+1,lease=? where id=?",
                (now + 60, j),
            )
            return j, a + 1, f


def finish(j, a, error):
    state = ("failed" if a >= 3 else "queued") if error else "done"
    with db(True) as q:
        changed = q(
            "update jobs set state=? where id=? and attempt=? and state='running'",
            (state, j, a),
        ).rowcount
    log(job=j, attempt=a, state=state if changed else "stale")


if __name__ == "__main__":
    while True:
        task = claim()
        if task:
            j, a, f = task
            log(job=j, attempt=a, state="running")
            time.sleep(30)
            finish(j, a, f)
        else:
            time.sleep(0.5)
