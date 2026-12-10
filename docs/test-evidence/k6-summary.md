# Load test (NFR-01)

Date: 2026-12-10. Script `tests/load/k6-script.js`, run with `bash tests/load/run.sh` against the
local production stack (Caddy HTTPS, gunicorn with 4 workers of 4 threads, PostgreSQL 16) holding
seed-v1. Ramp to 150 users in 90 s, hold 3 min. Every user signs in through the identity provider.

| Measure | Result | Target |
|---|---|---|
| Concurrent users | 150 | 150 |
| Application requests | 55,569 (about 199 per second) | |
| Response time p95 | 104 ms | under 2,000 ms |
| Response time average / maximum | 38 ms / 948 ms | |
| Failed requests | 0.00 % | under 1 % |
| Checks passed | 100 % | over 99 % |

Result: **passed**.

Limits of this test: load generator and server share one developer machine, with no real network
between them, and it exercises read screens only. Repeat it on the real host.
