# Release and response runbook

## Release gate

Require release-checks on the protected branch in GitHub before promoting an image. The workflow tests credit and access invariants, builds the shared image, smoke-tests Compose, scans Git history with Gitleaks, audits Python dependencies with pip-audit and checks the image with Trivy. Any test failure, detected secret, dependency advisory, high or critical image finding or scanner failure blocks approval. Lower image severities are outside the enforced filter and require manual review. Branch protection and publication are manual. Pin CI actions and base images by reviewed digest before production. Docker and hosted security scans were not executed in the local evidence run.

## Incident response

1. Triage. Record UTC times, deployment version and affected route. Check queue and worker heartbeat. Compare browser failures to API admissions. For access alerts group 401/403/404 and 429 by account and request ID. Distinguish polling mistakes from repeated access attempts.
2. Contain. Pause generation for billing anomalies. Stop the edge if exposure continues. Rotate SECRET and recreate the API if tokens leak, invalidating all demo tokens. Restrict access to the host.
3. Preserve. Save sanitized JSON events, deployment digest, CI findings and a consistent database snapshot under restricted access. Record capture time and hashes. Keep raw evidence out of public Git.
4. Remediate. Revert the faulty build, correct authorization or patch the dependency. Test the failure case and the expected success path. Reconcile holds and charges before resuming.
5. Recover. Restore service gradually. Check one completed job, a replay, a denied cross-account read and the oldest outstanding lease. Confirm the queue drains and error rates recover.
6. Communicate. Assign an incident lead, brief support on scope and update affected customers privately. Record the timeline, remaining uncertainty, next update time, owners and follow-up tests.
