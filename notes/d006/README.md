# D006 — Preventing overselling under contention

## ADR 001 — Reservation strategy

1. **Context** — Concurrent buyers can read the same remaining quantity and both reserve the last ticket.
2. **Decision** — Choose conditional UPDATE as the default design for the single inventory counter.
3. **Evidence** — Row locking and conditional UPDATE each passed 20/20 rounds. Conditional UPDATE had slightly better medians, with 10/20 paired p95 wins.
4. **Trade-off** — One guarded decrement expresses this rule directly. Complex decisions involving several rows may be easier to express with explicit locking.
5. **Revisit** — Reassess when reservation rules span multiple records. Investigate the missed 300 ms p95 target separately.

The experiment still initializes the strategy flag to row_lock for the original baseline.
The benchmark selects each strategy explicitly.

## Measurements on 2026-12-23

Each batch scheduled 200 one-ticket HTTPX requests together against the in-process
FastAPI app and fresh inventory of 100 in local PostgreSQL. These are medians of
20 per-batch nearest-rank p95 values and 20 batch throughputs (all responses
divided by wall time). Timing excludes inventory setup and verification.

| Run | Strategy | p95 (ms) | Requests/s | Strict passes | Oversold | Retries |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Learner](reservations-20261223-163342-129060.csv) | Row lock | 561.47 | 333.93 | 20/20 | 0 | — |
| Learner | Conditional UPDATE | 557.01 | 338.91 | 20/20 | 0 | — |
| [Agent](reservations-20261223-165225-716093.csv) | Row lock | 524.66 | 357.49 | 20/20 | 0 | 0 |
| Agent | Conditional UPDATE | 517.59 | 361.73 | 20/20 | 0 | 0 |
| Agent | SERIALIZABLE | 1792.47 | 107.56 | 0/20 | 0 | 9,431 |

The learner alternated two strategies. The agent rotated and reversed three.
Compare strategies within each experiment. A strict pass requires 100 HTTP 201,
100 HTTP 409, zero available, 100 reservation rows and 100 tickets reserved.

SERIALIZABLE committed 1,654 reservations. Another 2,346 requests exhausted
three retries and returned 503, leaving 346 tickets available across 20 batches.
Failed attempts rolled back both writes. Each retry reread inventory in a fresh
transaction. More retries might fill more inventory but add database work and
latency. Measure successful reservations, 503s, retries, p95 and database load
before changing the limit. No strategy met the latency target here.

## Reproduction

With the local test database ready, run from the repository root.

```sh
.venv/bin/python -m pytest -v --tb=short
.venv/bin/python scripts/benchmark_reservations.py
```

The final agent test run passed all 13 tests, including the last-ticket race,
failed INSERT rollback, commit retry and exhaustion. The current benchmark writes
a new three-strategy CSV in the working directory and commits fresh test rows.
