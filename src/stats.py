"""Count outcomes by origin so fixture results never inflate model statistics."""

from collections import Counter, defaultdict


def summarize(rows):
    counts = defaultdict(Counter)
    reasons = defaultdict(Counter)
    run_ids = set()
    for row in rows:
        run_id = row["run_id"]
        if run_id in run_ids:
            raise ValueError(f"Duplicate run_id: {run_id}")
        run_ids.add(run_id)
        source, status = row["source"], row["status"]
        if source not in {"model", "fixture"} or status not in {"PASS", "FAIL", "ERROR"}:
            raise ValueError(f"Invalid source or outcome for run_id {run_id}")
        counts[source][status] += 1
        if status != "PASS":
            reasons[source][f"{status}:{row['reason_code']}"] += 1

    by_source = {}
    for source, counter in counts.items():
        passed, failed, errors = (counter[key] for key in ("PASS", "FAIL", "ERROR"))
        by_source[source] = {
            "attempts": passed + failed + errors,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "accepted": passed,
            "pass_rate": passed / (passed + failed) if passed + failed else None,
        }
    return {
        "by_source": by_source,
        "reasons_by_source": {source: dict(counter) for source, counter in reasons.items()},
    }
