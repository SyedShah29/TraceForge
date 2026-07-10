# TraceForge — Tasks Schema v2

CATEGORIES = [
    "file_operations",
    "scripting",
    "api_interactions",
    "browser_workflows",
    "desktop_workflows",
]

DIFFICULTIES = ["easy", "medium", "hard"]

ACTION_TYPES = [
    "bash",
    "python",
    "api_call",
    "file_write",
    "file_read",
    "browser_navigate",
    "browser_click",
    "browser_type",
    "browser_scrape",
    "desktop_click",
    "desktop_type",
    "desktop_screenshot",
    "desktop_hotkey",
]

BROWSER_ACTION_TYPES = {
    "browser_navigate",
    "browser_click",
    "browser_type",
    "browser_scrape",
}

DESKTOP_ACTION_TYPES = {
    "desktop_click",
    "desktop_type",
    "desktop_screenshot",
    "desktop_hotkey",
}

TRAJECTORY_SCHEMA_V2 = {
    "task_id": "str — unique identifier e.g. file_ops_001",
    "category": "str — one of categories above",
    "difficulty": "str — easy | medium | hard",
    "instruction": "str — natural-language task description",
    "model_used": "str — LLM model used to generate (e.g. deepseek-v4-flash)",
    "trajectory": [
        {
            "step": "int — 1-indexed",
            "thought": "str — WHY this step is needed",
            "action": "str — one of ACTION_TYPES",
            "command": "str — exact runnable command",
            "observation": "str — real captured stdout/stderr",
            "returncode": "int — 0=success",
            "screenshot_b64": "str|null — base64 screenshot for browser/desktop steps",
            "semantic_score": "float|null — cosine similarity vs recorded observation (set by validator)",
            "latency_ms": "int|null — execution time in milliseconds",
        }
    ],
    "success": "bool — all steps succeeded",
    "validated": "bool — harness confirmed",
    "quality_score": "float|null — mean semantic similarity across all steps (0–1)",
    "token_cost": {
        "input_tokens": "int",
        "output_tokens": "int",
        "estimated_usd": "float",
    },
    "timestamp": "str — ISO 8601 UTC",
    "environment": {
        "os": "str",
        "shell": "str",
        "python": "str",
        "working_dir": "str",
        "executor": "str — subprocess | docker | e2b",
    },
}
