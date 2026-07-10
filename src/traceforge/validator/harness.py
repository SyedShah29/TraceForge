from __future__ import annotations
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

from traceforge.tasks.schema import BROWSER_ACTION_TYPES, DESKTOP_ACTION_TYPES
from traceforge.executor import get_executor
from traceforge.validator.schema_validator import validate_schema
from traceforge.validator.semantic_checker import SemanticChecker

TRAJECTORY_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "trajectories.jsonl"


def load_trajectories(filepath: str | Path | None = None) -> list[dict]:
    path = Path(filepath) if filepath else TRAJECTORY_FILE
    if not path.exists():
        return []
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"[WARN] Invalid JSON at line {line_num}: {e}")
    return records


def save_trajectories(records: list[dict], filepath: str | Path | None = None) -> None:
    path = Path(filepath) if filepath else TRAJECTORY_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def replay_and_validate(
    record: dict,
    executor_backend: str = "subprocess",
    semantic_threshold: float = 0.85,
    timeout: int = 120,
) -> bool:
    task_id = record.get("task_id", "unknown")
    checker = SemanticChecker(threshold=semantic_threshold)
    executor = get_executor(executor_backend)

    print(f"\n{'=' * 60}")
    print(f"  Replaying: {task_id}")
    print(f"  Executor:  {executor.name}")
    print(f"  Threshold: {semantic_threshold}")
    print(f"  {record.get('instruction', '')[:70]}...")
    print(f"{'=' * 60}")

    schema_errors = validate_schema(record)
    if schema_errors:
        print(f"[SCHEMA FAIL] {len(schema_errors)} issue(s):")
        for err in schema_errors:
            print(f"  FAIL {err}")
        record["validated"] = False
        return False

    step_scores: list[float] = []
    mismatches: list[dict] = []

    for i, step in enumerate(record.get("trajectory", [])):
        action = step.get("action", "")
        command = step.get("command", "")
        expected_obs = step.get("observation", "")
        expected_rc = step.get("returncode", 0)

        # Skip browser / desktop steps (replay not possible without live browser)
        if action in BROWSER_ACTION_TYPES or action in DESKTOP_ACTION_TYPES:
            print(f"  [Step {i+1}] SKIP ({action} — browser/desktop replay not supported)")
            continue

        print(f"  [Step {i+1}] {action}: {command[:55]}...")
        result = executor.run(action, command, timeout=timeout)

        actual_rc = result.returncode
        actual_obs = result.observation

        # Return code check
        rc_ok = actual_rc == expected_rc
        if not rc_ok:
            mismatches.append({"step": i+1, "field": "returncode",
                                "expected": expected_rc, "actual": actual_rc})
            print(f"    FAIL returncode: expected={expected_rc}, actual={actual_rc}")

        # Semantic observation check
        if expected_obs == "":
            obs_ok, score, method = True, 1.0, "empty"
        else:
            obs_ok, score, method = checker.best_match(expected_obs, actual_obs)

        step["semantic_score"] = round(score, 4)
        step["latency_ms"] = result.latency_ms
        step_scores.append(score)

        if not obs_ok:
            mismatches.append({"step": i+1, "field": "observation",
                                "score": round(score, 4), "method": method,
                                "expected": expected_obs[:80], "actual": actual_obs[:80]})
            print(f"    FAIL obs mismatch [{method}] score={score:.3f} < {semantic_threshold}")
        else:
            status = "OK PASS" if rc_ok else "⚠ RC-FAIL"
            print(f"    {status} [{method}] score={score:.3f}")

    all_pass = len(mismatches) == 0
    quality_score = round(sum(step_scores) / len(step_scores), 4) if step_scores else None

    record["validated"] = all_pass
    record["quality_score"] = quality_score

    print(f"\n  {'OK VALID' if all_pass else 'FAIL INVALID'} — quality={quality_score}")
    if mismatches:
        print(f"  {len(mismatches)} mismatch(es) found")

    return all_pass


def run_harness(
    filepath: str | Path | None = None,
    output: str | Path | None = None,
    executor_backend: str = "subprocess",
    semantic_threshold: float = 0.85,
    task_id: str | None = None,
) -> dict:
    records = load_trajectories(filepath)
    if not records:
        print("[TraceForge] No trajectories found.")
        return {}

    if task_id:
        records = [r for r in records if r.get("task_id") == task_id]
        if not records:
            print(f"[TraceForge] Task '{task_id}' not found.")
            return {}

    print(f"\n{'=' * 60}")
    print(f"  TRACEFORGE HARNESS")
    print(f"  {len(records)} trajectory record(s) loaded")
    print(f"{'=' * 60}")

    summary = {"total": 0, "valid": 0, "invalid": 0, "skipped": 0}

    for record in records:
        summary["total"] += 1
        category = record.get("category", "")

        # Browser-only trajectories: schema-check only, no replay
        if category == "browser_workflows" or category == "desktop_workflows":
            errors = validate_schema(record)
            if errors:
                print(f"[SKIP-INVALID] {record['task_id']}: schema errors")
                record["validated"] = False
                summary["invalid"] += 1
            else:
                print(f"[SKIP] {record['task_id']}: {category} (schema OK)")
                record["validated"] = True
                summary["valid"] += 1
            continue

        passed = replay_and_validate(record, executor_backend, semantic_threshold)
        if passed:
            summary["valid"] += 1
        else:
            summary["invalid"] += 1

    save_trajectories(records, output or filepath)

    print(f"\n{'=' * 60}")
    print(f"  HARNESS SUMMARY")
    print(f"{'=' * 60}")
    print(f"  Total:    {summary['total']}")
    print(f"  OK Valid:  {summary['valid']}")
    print(f"  FAIL Invalid:{summary['invalid']}")
    print(f"  -> Skipped:{summary['skipped']}")
    print(f"{'=' * 60}\n")

    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TraceForge Validation Harness")
    parser.add_argument("--file", type=str, help="JSONL file to validate")
    parser.add_argument("--output", type=str, help="Output file (default: overwrite input)")
    parser.add_argument("--task-id", type=str, help="Validate a single task")
    parser.add_argument("--executor", choices=["subprocess", "docker"], default="subprocess")
    parser.add_argument("--threshold", type=float, default=0.85, help="Semantic similarity threshold (0–1)")
    args = parser.parse_args()

    run_harness(
        filepath=args.file,
        output=args.output,
        executor_backend=args.executor,
        semantic_threshold=args.threshold,
        task_id=args.task_id,
    )
