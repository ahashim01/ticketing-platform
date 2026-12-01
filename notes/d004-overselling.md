# D004 — Reproducing overselling

Prediction recorded before testing: more than 100 tickets can be reserved if buyers read the same available count before either writes its computed value.

Experiment: five learner-run batches on the local FastAPI/PostgreSQL setup. Each used a fresh, committed ticket type with capacity 100 and 200 one-ticket requests scheduled together. The test counted committed reservation quantity for that ticket type after all responses returned.

| Run | HTTP 201 | Quantity reserved | Capacity | Oversold |
| --- | ---: | ---: | ---: | ---: |
| 1 | 200 | 200 | 100 | 100 |
| 2 | 200 | 200 | 100 | 100 |
| 3 | 200 | 200 | 100 | 100 |
| 4 | 200 | 200 | 100 | 100 |
| 5 | 200 | 200 | 100 | 100 |

The predicted race manifested in all five runs. The totals do not establish the exact SQL interleaving.

## Example with one ticket left

1. Buyers A and B each read available = 1 before either has committed a decrement.
2. Both calculate 0 in Python. Each sends a literal 0 in its UPDATE, so the second write leaves the counter at 0.
3. Both insert and commit a one-ticket reservation. The inventory CHECK accepts 0 within the allowed bounds; it never compares the counter to the total quantity in reservations.
