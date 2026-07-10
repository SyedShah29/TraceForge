from __future__ import annotations
from traceforge.tasks.schema import CATEGORIES, DIFFICULTIES, ACTION_TYPES


def validate_schema(record: dict) -> list[str]:
    """Returns a list of schema error strings. Empty list = valid."""
    errors = []

    for field in ("task_id", "category", "difficulty", "instruction", "trajectory"):
        if field not in record:
            errors.append(f"Missing required field: '{field}'")

    category = record.get("category")
    if category not in CATEGORIES:
        errors.append(f"Invalid category '{category}'. Must be one of: {CATEGORIES}")

    difficulty = record.get("difficulty")
    if difficulty not in DIFFICULTIES:
        errors.append(f"Invalid difficulty '{difficulty}'. Must be one of: {DIFFICULTIES}")

    for i, step in enumerate(record.get("trajectory", []), 1):
        if "thought" not in step:
            errors.append(f"Step {i}: missing 'thought'")
        if "command" not in step:
            errors.append(f"Step {i}: missing 'command'")
        if "returncode" not in step:
            errors.append(f"Step {i}: missing 'returncode'")
        action = step.get("action", "")
        if action not in ACTION_TYPES:
            errors.append(f"Step {i}: invalid action '{action}'. Must be one of: {ACTION_TYPES}")
        # Detect hardcoded home paths
        cmd = step.get("command", "")
        if "/home/" in cmd and any(x in cmd for x in ["/home/user", "/home/ubuntu"]):
            errors.append(f"Step {i}: hardcoded absolute path detected in command")

    return errors
