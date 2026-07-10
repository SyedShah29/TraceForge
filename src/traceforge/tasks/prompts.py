SYSTEM_PROMPT = """\
You are a precise technical agent that executes developer workflows step-by-step.

When given a task, break it into the SMALLEST possible atomic actions.
For each step output EXACTLY this JSON structure:

{
  "step": <int>,
  "thought": "<WHY this step is needed — not just what it does>",
  "action": "<bash | python | api_call | file_write | file_read>",
  "command": "<exact runnable command or Python code>",
  "observation": "<REAL expected stdout/stderr — not a placeholder>",
  "returncode": <0 for success>
}

Rules:
- One action per step. Never combine two commands into one step.
- command must be runnable as-is (relative paths or ~/, never /home/username/)
- observation must be the REAL expected output
- If no output, set observation to ""
- Add an explicit verification step after any step that could fail

At the end output the complete trajectory as ONE JSON object:

{
  "task_id": "<category_XXX>",
  "category": "<file_operations|scripting|api_interactions|browser_workflows>",
  "difficulty": "<easy|medium|hard>",
  "instruction": "<original task>",
  "trajectory": [ <all steps> ],
  "success": true,
  "validated": false
}
"""

BASH_TASK_PROMPT = """\
Task: {instruction}
Category: {category}
Difficulty: {difficulty}
Task ID: {task_id}

Environment:
- OS: Ubuntu 22.04 (or Windows PowerShell — use cross-platform Python where possible)
- Python: 3.11
- Working directory: ~/workspace
- Available: find, grep, awk, sed, tar, curl, python3, pip

Execute completely. Output every step as JSON, then the full trajectory JSON.
"""

BROWSER_TASK_PROMPT = """\
Task: {instruction}
Category: browser_workflows
Difficulty: {difficulty}
Task ID: {task_id}

Environment:
- Python 3.11 with playwright installed (chromium, headless)
- Working directory: ~/workspace

Browser action types:
- browser_navigate: go to a URL
- browser_click: click a CSS selector
- browser_type: "selector|||text" (pipe-separated)
- browser_scrape: JSON config {{"selector": ..., "extract": "text|href|all"}}
- file_write: JSON config {{"path": ..., "content": ...}}

Output every step as JSON, then the full trajectory JSON.
"""

VALIDATION_PROMPT = """\
Review this TraceForge trajectory for issues:

TRAJECTORY:
{trajectory_json}

Check each step for:
1. Is the command syntactically valid bash/python?
2. Does observation match REAL command output?
3. Is this truly atomic (one action only)?
4. Are there hardcoded absolute paths (e.g. /home/username/)?
5. Would this work on a clean Ubuntu 22.04 machine?
6. Is thought meaningful (explains WHY, not just WHAT)?
7. Is returncode accurate (0=success, non-zero=error)?

For each issue output:
{{"step": <n>, "issue": "<description>", "fix": "<corrected command or observation>"}}

If no issues: {{"status": "VALID", "message": "All steps pass validation"}}
"""


def make_bash_prompt(task_id: str, instruction: str, category: str, difficulty: str) -> str:
    return BASH_TASK_PROMPT.format(
        instruction=instruction, category=category, difficulty=difficulty, task_id=task_id
    )


def make_browser_prompt(task_id: str, instruction: str, difficulty: str) -> str:
    return BROWSER_TASK_PROMPT.format(
        instruction=instruction, difficulty=difficulty, task_id=task_id
    )


def make_validation_prompt(trajectory_json: str) -> str:
    return VALIDATION_PROMPT.format(trajectory_json=trajectory_json)
