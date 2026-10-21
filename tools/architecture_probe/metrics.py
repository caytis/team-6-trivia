"""Conservative, provisional criteria; no claim of complete-system compliance."""
import math


def assess(sample):
    values = sorted(sample["latencies_ms"])
    checks = {
        "all_requests_under_1s": bool(values) and max(values) < 1000,
        "no_request_errors": sample["errors"] == 0,
        "expected_answer_count": sample["actual"] == sample["expected"],
        "no_duplicate_answers": sample["duplicates"] == 0,
        "scores_correct": sample["scores_correct"],
        "overlapping_server_requests": sample["clients"] == 1 or sample["peak_inflight"] > 1,
        "all_request_measurements_present": len(values) == sample["expected"],
    }
    return {
        "passed": all(checks.values()), "checks": checks,
        "min_ms": round(min(values), 3) if values else None,
        "median_ms": round(values[(len(values)-1)//2], 3) if values else None,
        "p95_ms": round(values[math.ceil(.95*len(values))-1], 3) if values else None,
        "p99_ms": round(values[math.ceil(.99*len(values))-1], 3) if values else None,
        "max_ms": round(max(values), 3) if values else None,
    }
