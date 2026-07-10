from __future__ import annotations
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from traceforge.tasks.schema import CATEGORIES, DIFFICULTIES, ACTION_TYPES, BROWSER_ACTION_TYPES
from traceforge.executor import get_executor

TRAJECTORY_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "trajectories.jsonl"


def record_trajectory(
    task_id: str,
    category: str,
    difficulty: str,
    instruction: str,
    steps: list[dict],
    output_file: str | Path | None = None,
    executor_backend: str = "subprocess",
    model_used: str = "manual",
    token_cost: dict | None = None,
) -> dict:
    if category not in CATEGORIES:
        raise ValueError(f"Invalid category: {category!r}")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Invalid difficulty: {difficulty!r}")

    executor = get_executor(executor_backend)
    trajectory: list[dict] = []
    all_success = True

    for i, step in enumerate(steps):
        action = step.get("action", "bash")
        command = step.get("command", "")
        thought = step.get("thought", "")

        # Skip browser/desktop actions in bash recorder
        if action in BROWSER_ACTION_TYPES:
            print(f"  [WARN] Step {i+1}: Browser action '{action}' skipped in bash recorder")
            trajectory.append({
                "step": i+1, "thought": thought, "action": action,
                "command": command, "observation": "", "returncode": 0,
            })
            continue

        if action not in ACTION_TYPES:
            raise ValueError(f"Step {i+1}: Invalid action '{action}'")

        print(f"  [Step {i+1}] {action}: {command[:75]}...")
        t0 = time.monotonic()
        result = executor.run(action, command)
        latency_ms = int((time.monotonic() - t0) * 1000)

        observation = result.observation
        rc = result.returncode

        if rc != 0:
            all_success = False
            print(f"    FAILED (rc={rc}): {result.stderr[:150]}")
        else:
            print(f"    OK ({len(observation)} chars, {latency_ms}ms)")

        trajectory.append({
            "step": i + 1,
            "thought": thought,
            "action": action,
            "command": command,
            "observation": observation,
            "returncode": rc,
            "latency_ms": latency_ms,
        })

    import platform
    record = {
        "task_id": task_id,
        "category": category,
        "difficulty": difficulty,
        "instruction": instruction,
        "model_used": model_used,
        "trajectory": trajectory,
        "success": all_success,
        "validated": False,
        "quality_score": None,
        "token_cost": token_cost or {"input_tokens": 0, "output_tokens": 0, "estimated_usd": 0.0},
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.system() + " " + platform.release(),
            "python": platform.python_version(),
            "executor": executor_backend,
            "working_dir": "~/workspace",
        },
    }

    out_path = Path(output_file) if output_file else TRAJECTORY_FILE
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    status = "OK" if all_success else "FAIL"
    print(f"\n  {status} Saved '{task_id}' -> {out_path}")
    return record


def load_from_json(json_str: str) -> dict:
    data = json.loads(json_str)
    steps = [
        {"thought": s.get("thought", ""), "action": s.get("action", "bash"), "command": s.get("command", "")}
        for s in data.get("trajectory", [])
    ]
    return {
        "task_id": data["task_id"],
        "category": data["category"],
        "difficulty": data["difficulty"],
        "instruction": data["instruction"],
        "steps": steps,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TraceForge Bash Recorder")
    parser.add_argument("--json", type=str, help="Trajectory JSON string or file path")
    parser.add_argument("--task-id", type=str, help="Task ID from prompt bank")
    parser.add_argument("--output", type=str, help="Output JSONL file")
    parser.add_argument("--executor", choices=["subprocess", "docker"], default="subprocess")
    args = parser.parse_args()

    if args.json:
        src = args.json
        if Path(src).is_file():
            src = Path(src).read_text()
        parsed = load_from_json(src)
        record_trajectory(**parsed, steps=parsed["steps"], output_file=args.output, executor_backend=args.executor)
    elif args.task_id:
        from traceforge.tasks.prompt_bank import TASK_BY_ID
        task = TASK_BY_ID.get(args.task_id)
        if not task:
            print(f"Unknown task_id: {args.task_id}")
            sys.exit(1)
        print(f"Task: {task['instruction']}")
        print("Paste trajectory JSON, then press Ctrl+D (Ctrl+Z on Windows):")
        parsed = load_from_json(sys.stdin.read())
        record_trajectory(**parsed, steps=parsed["steps"], output_file=args.output, executor_backend=args.executor)
    else:
        parser.print_help()
