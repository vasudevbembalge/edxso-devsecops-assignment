# Evidence and limitations

## Load test

Debian 13 Linux sandbox, AMD EPYC 9V74, nproc 9, 9.7 GiB visible RAM, Python 3.12.16, SQLite 3.55.0, Flask 3.1.3, Waitress 3.0.2 (16 threads), Locust 2.49.0. Generator, one API and one worker shared the host. Direct loopback HTTP without NGINX. Fresh local WAL database per run. Fifty fictional accounts each submitted once behind a start barrier. Only lock wait changed.

|Lock wait|Accepted|503|Mean ms|p95 ms|Burst requests/s|Queued / running|
|---|---:|---:|---:|---:|---:|---:|
|0 seconds|4/50|46|54.71|70|563.0|3 / 1|
|10 seconds|50/50|0|74.13|120|296.6|49 / 1|

[Before](evidence/run-0_stats.csv) · [After](evidence/run-10_stats.csv) · [Failures](evidence/run-0_failures.csv) · [Before queue](evidence/queue-0.txt) · [After queue](evidence/queue-10.txt)

Immediate contention on the single writer was the first apparent bottleneck. The API maps SQLite operational errors to 503 without recording the exact subtype. The controlled change supports lock contention as the cause. Locust burst rates include fast failures, so the higher first number is misleading. Waiting traded latency for successful admission. Snapshots were taken roughly five seconds later. The test stopped before the queue drained. At 30 seconds per job, one worker would need about 25 minutes for 50 successes, an estimate. Measure sustained load and add capacity with admission limits before offering a service.

## Reproduction

Use a disposable copy on Linux or WSL with Python 3.12, bash and port 8000 free. The scripts overwrite evidence. Use only this local demo.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt locust==2.49.0 playwright
python verify.py
bash bench.sh
python -m playwright install chromium
python capture.py
```

CHROME can point to an existing compatible Chromium binary. The recorded run used a headless Chromium binary via CHROME. Inspect the counts in both CSVs even when the script exits successfully. The baseline expects Locust failures.

## Security assessment

![Trust boundaries](trust.png)

The public surface on localhost consists of / and /ui.js. An agent can read the bundle, see paths, observe its own bearer header and copy rendered results. The browser check searched both assets for the runtime secret and two token values. The local network trace shows same-origin generation, polling, telemetry and metrics. No prompts, cloud keys, object store, uploads, Supabase, live AI integrations or public file listing are required. Public routes and display labels are expected. Keep actual generation logic and keys outside the client. A public source repository exposes all committed logic, so this project uses only simulation.

|Risk|Asset and threat|Control and evidence|Impact|Owner and next fix|Retest|
|---|---|---|---|---|---|
|🔴 High|Other users' records or ops data|Owner predicate, role check, security.log|Private record disclosure|API team, add DB-enforced policies before real tenants|Owner 200, second account 404, ops denied 403|
|🔴 High|Shared database access|Local volume, UID 10001, restrictive umask, no public DB route|Compromised process could read every row|Platform, split SQL roles and enforce row isolation|HTTP DB request 404, process separation pending|
|🟠 Medium|Bulk reads|Account throttle, 30 sequential synthetic reads|Content copying and compute costs|Edge team, add shared counters for multiple replicas|Before 30 allowed, after 25 allowed and 5 rejected|
|🟠 Medium|Framing the console|CSP frame-ancestors directive|Unintended clicks|Frontend, keep header test in CI|Before absent, after deny all framing|
|🟠 Medium|Credential exposure|Runtime injection, no browser storage, browser.log|Account takeover|Platform, use expiring sessions and rotation|Two sampled tokens and root secret absent in assets|
|🟠 Medium|Lost credits|Unique keys and fenced settlement|Duplicate billing|Billing, reconcile provider events before paid use|Replay, expired lease and terminal release passed|

[Control test log](evidence/security.log) · [Browser trace](evidence/browser.log) · [Test code](verify.py)

The two before/after controls compare an unprotected in-memory Flask fixture to the protected app using its test client. They demonstrate the effect of throttling and framing protection, not a historical production vulnerability. The scrape simulation repeats one owned synthetic record. It does not measure distributed scraping. The API counts completed responses in memory, so concurrent bursts can overshoot. The NGINX configuration limits IP traffic to 8 requests/second with a 55-request burst, rejects unknown routes, query strings, excess body size and unsupported methods. Its home-page JavaScript cookie check filters simple clients only. A browser agent can execute JavaScript. Neither that check nor throttling guarantees confidentiality. Test the proxy separately after deployment. Avoid exposing this HTTP lab outside loopback.
