# Load Testing Report

## 1. Objective

Evaluate API reliability, response time, throughput and queue
behaviour under 50 concurrent generation requests.

## 2. Test Environment

- Host OS: Windows 11
- Platform: Docker Desktop
- Container: python:3.12-slim
- Load testing tool: Locust 2.49.0
- Application: Flask with Waitress
- Database: SQLite with WAL mode
- Worker count: 1
- Concurrent users: 50
- Generation duration: 30 seconds
- Endpoint: POST /api/generate
- Test data: Synthetic users
- Network: Container-local loopback, excluding NGINX

## 3. Results

| Metric | Before | After |
|---|---:|---:|
| Total requests | 50 | 50 |
| Successful requests | 3 | 50 |
| Failed requests | 47 | 0 |
| Success rate | 6% | 100% |
| Failure rate | 94% | 0% |
| Average response time | 158.98 ms | 368.71 ms |
| Median response time | 170 ms | 230 ms |
| P95 response time | 190 ms | 1300 ms |
| Throughput | 213.34 req/s | 33.02 req/s |
| Successful throughput | 12.80 req/s | 33.02 req/s |
| Queued jobs | 2 | 49 |
| Running jobs | 1 | 1 |

## 4. Bottleneck Identification

The initial test produced 47 HTTP 503 errors.
The results strongly indicate SQLite write-lock contention
under simultaneous job submissions.

The application maps SQLite operational errors to HTTP 503.
The exact SQLite error subtype was not recorded.

## 5. Optimization Implemented

The SQLite connection timeout was increased from
0 seconds to 10 seconds, allowing competing requests
to wait for database availability.

## 6. Queue Behaviour

Before optimization, three jobs were accepted,
with one running and two waiting.

After optimization, all 50 jobs were accepted,
with one running and 49 waiting.

The benchmark measured job submission and queue formation.
Full queue completion was not measured.

## 7. Trade-offs

Average response time increased because requests waited
for database access. The successful request throughput
increased by approximately 158%.

The higher initial raw throughput included failed requests.

## 8. Future Improvements

- Introduce PostgreSQL for higher write concurrency.
- Introduce a dedicated Redis message broker.
- Implement multiple workers with appropriate monitoring.
- Implement queue-based autoscaling.
- Conduct sustained load and endurance testing.

## 9. Evidence

- evidence/windows-load/run-0_stats.csv
- evidence/windows-load/run-10_stats.csv
- evidence/windows-load/run-0_failures.csv
- evidence/windows-load/queue-0.txt
- evidence/windows-load/queue-10.txt
- locustfile.py
- bench.sh

## 10. Conclusion

Increasing the database lock timeout improved job
submission reliability from 6% to 100% during the
controlled 50-user burst test. Worker processing
capacity remains a scalability limitation.