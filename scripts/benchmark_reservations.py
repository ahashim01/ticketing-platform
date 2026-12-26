"""Run from the repo root with .venv/bin/python scripts/benchmark_reservations.py.

Each batch commits fresh inventory and reservations to the local test database.
"""

import asyncio
import csv
import sys
from collections import Counter
from datetime import datetime
from itertools import combinations
from math import ceil
from pathlib import Path
from statistics import median

# Match pytest's import paths for the existing, non-package test helpers.
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_conditional_update import inventory_state
from test_overselling import seed_inventory, send_batch

from app.routes import reservations

ROUNDS = 20
BUYERS = 200
CAPACITY = 100
STRATEGIES = ("row_lock", "conditional_update", "serializable")


def measure(strategy):
    reservations.strategy = strategy
    ticket_type_id = seed_inventory(CAPACITY)
    responses, durations, wall = asyncio.run(send_batch(ticket_type_id, BUYERS))
    statuses = Counter(response.status_code for response in responses)
    available, records, reserved = inventory_state(ticket_type_id)
    retries = [
        int(r.headers[reservations.RETRY_HEADER]) if strategy == "serializable" else 0
        for r in responses
    ]
    # Exhaustion can leave inventory unsold. Keep measuring only if every
    # committed reservation and every response is accounted for.
    safe = (
        len(responses) == BUYERS
        and set(statuses) <= ({201, 409, 503} if strategy == "serializable" else {201, 409})
        and records == reserved == statuses[201] <= CAPACITY
        and available == CAPACITY - reserved
        and (not statuses[409] or available == 0)
        and all(n == len(reservations.BACKOFF_SECONDS)
                for r, n in zip(responses, retries) if r.status_code == 503)
    )
    correct = (
        statuses == {201: CAPACITY, 409: BUYERS - CAPACITY}
        and (available, records, reserved) == (0, CAPACITY, CAPACITY)
    )
    return {
        "strategy": strategy,
        "ticket_type_id": ticket_type_id,
        "buyers": BUYERS,
        "capacity": CAPACITY,
        "http_201": statuses[201],
        "http_409": statuses[409],
        "http_503": statuses[503],
        "http_other": len(responses) - statuses[201] - statuses[409] - statuses[503],
        "retries": sum(retries),
        "retried_requests": sum(n > 0 for n in retries),
        "safe": safe,
        "available": available,
        "records": records,
        "reserved": reserved,
        "oversold": max(0, reserved - CAPACITY),
        "correct": correct,
        "p95_ms": sorted(durations)[ceil(0.95 * BUYERS) - 1] * 1000,
        "wall_s": wall,
        "requests_per_s": BUYERS / wall,
    }


def summarize(rounds):
    for strategy in STRATEGIES:
        rows = [group[strategy] for group in rounds]
        print(f"\n{strategy}: {sum(r['correct'] for r in rows)}/{len(rows)} strict passes")
        print(f"  retries={sum(r['retries'] for r in rows)} 503s={sum(r['http_503'] for r in rows)}")
        for metric in ("p95_ms", "wall_s", "requests_per_s"):
            values = [row[metric] for row in rows]
            print(
                f"  {metric} median={median(values):.4f} "
                f"min={min(values):.4f} max={max(values):.4f}"
            )


    for left, right in combinations(STRATEGIES, 2):
        for metric in ("p95_ms", "wall_s", "requests_per_s"):
            wins = Counter()
            for group in rounds:
                a, b = group[left][metric], group[right][metric]
                if a == b:
                    wins["ties"] += 1
                else:
                    left_wins = a > b if metric == "requests_per_s" else a < b
                    wins[left if left_wins else right] += 1
            print(f"{metric} paired wins: {left}={wins[left]} {right}={wins[right]} ties={wins['ties']}")


def main():
    path = Path(f"reservations-{datetime.now():%Y%m%d-%H%M%S-%f}.csv")
    original = reservations.strategy
    rounds = []
    try:
        with path.open("x", newline="", encoding="utf-8") as output:
            print(f"Batch results: {path.resolve()}", flush=True)
            writer = None
            for number in range(1, ROUNDS + 1):
                # Rotate the middle strategy and reverse each consecutive pair.
                shift = ((number - 1) // 2) % len(STRATEGIES)
                order = STRATEGIES[shift:] + STRATEGIES[:shift]
                if number % 2 == 0:
                    order = order[::-1]
                group = {}
                for position, strategy in enumerate(order, start=1):
                    print(f"Round {number}/{ROUNDS}, batch {position}: {strategy}", flush=True)
                    row = {"round": number, "position": position, **measure(strategy)}
                    if writer is None:
                        writer = csv.DictWriter(output, fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                    output.flush()
                    if not row["safe"]:
                        raise SystemExit(f"Correctness failed. Stopped at {row}")
                    group[strategy] = row
                rounds.append(group)
    finally:
        reservations.strategy = original
    print(f"\nAll {len(STRATEGIES) * ROUNDS} batches passed inventory safety checks.")
    summarize(rounds)


if __name__ == "__main__":
    main()
