#!/bin/bash
set -eu
export SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
tmp=$(mktemp -d)
for wait in 0 10; do
 export DB=$tmp/$wait.db
 LOCK_WAIT=$wait python api.py >evidence/api-$wait.jsonl &
 api=$!
 sleep 1
 python core.py >evidence/worker-$wait.jsonl &
 worker=$!
 trap 'kill "$api" "$worker" || true' EXIT
 sleep 1
 locust --headless -u 50 -r 50 -t 15s -H http://127.0.0.1:8000 --csv evidence/run-$wait >evidence/load-$wait.txt 2>&1 || test $? = 1
 python -c 'from core import db
with db() as q: print(list(q("select state,count(*) from jobs group by state")))' >evidence/queue-$wait.txt
 kill "$api" "$worker"
 trap - EXIT
done
