import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from traceforge.recorder.bash_recorder import record_trajectory

OUTPUT = "data/trajectories.jsonl"
if Path(OUTPUT).exists():
    Path(OUTPUT).unlink()

W = "test_workspace"
os.makedirs(W, exist_ok=True)

DEMO_TRAJECTORIES = [
    {
        "task_id": "file_ops_005",
        "category": "file_operations",
        "difficulty": "easy",
        "instruction": "Create a directory tree under ~/workspace/: src/, tests/, docs/, data/ — each with a placeholder README.md",
        "steps": [
            {
                "thought": "Create all four directories at once using Python for cross-platform support",
                "action": "python",
                "command": (
                    "import os\n"
                    f"for d in ['src', 'tests', 'docs', 'data']:\n"
                    f"    os.makedirs(os.path.join(r'{W}', d), exist_ok=True)\n"
                    "print('Created 4 directories')\n"
                ),
            },
            {
                "thought": "Write placeholder README.md into each directory",
                "action": "python",
                "command": (
                    "import os\n"
                    f"base = r'{W}'\n"
                    "readme_content = {'src': '# Source', 'tests': '# Tests', 'docs': '# Docs', 'data': '# Data'}\n"
                    "for d, content in readme_content.items():\n"
                    "    with open(os.path.join(base, d, 'README.md'), 'w') as f:\n"
                    "        f.write(content + '\\n')\n"
                    "print('Created 4 README.md files')\n"
                ),
            },
            {
                "thought": "Verify the directory tree was created",
                "action": "python",
                "command": (
                    "import os\n"
                    f"for root, dirs, files in os.walk(r'{W}'):\n"
                    f"    level = root.replace(r'{W}', '').count(os.sep)\n"
                    "    indent = ' ' * 2 * level\n"
                    "    print(f'{indent}{os.path.basename(root)}/')\n"
                    "    for file in files:\n"
                    "        print(f'{indent}  {file}')\n"
                ),
            },
        ],
    },
    {
        "task_id": "script_004",
        "category": "scripting",
        "difficulty": "easy",
        "instruction": "Generate a secure random 16-character password and save to password.txt",
        "steps": [
            {
                "thought": "Generate password using secrets module (more secure than random)",
                "action": "python",
                "command": (
                    "import secrets, string\n"
                    "chars = string.ascii_letters + string.digits + '!@#$%^&*'\n"
                    "password = ''.join(secrets.choice(chars) for _ in range(16))\n"
                    "print('Generated password:', password)\n"
                    f"with open(r'{W}/password.txt', 'w') as f:\n"
                    "    f.write(password)\n"
                    "print('Saved to password.txt')\n"
                ),
            },
            {
                "thought": "Verify file was written with correct length",
                "action": "python",
                "command": (
                    f"with open(r'{W}/password.txt') as f:\n"
                    "    pw = f.read().strip()\n"
                    "print(f'Password: {pw}')\n"
                    "print(f'Length: {len(pw)} characters')\n"
                    "assert len(pw) == 16, 'Wrong length!'\n"
                    "print('Assertion passed: 16 chars confirmed')\n"
                ),
            },
        ],
    },
    {
        "task_id": "script_003",
        "category": "scripting",
        "difficulty": "medium",
        "instruction": "Parse a JSON log file and filter ERROR entries to errors.json",
        "steps": [
            {
                "thought": "Create sample JSON log file with mixed log levels",
                "action": "python",
                "command": (
                    "import json\n"
                    "logs = [\n"
                    "    {'timestamp': '2026-07-01T10:00:00', 'level': 'INFO', 'message': 'App started'},\n"
                    "    {'timestamp': '2026-07-01T10:01:00', 'level': 'ERROR', 'message': 'DB connection failed'},\n"
                    "    {'timestamp': '2026-07-01T10:02:00', 'level': 'WARN', 'message': 'Slow query'},\n"
                    "    {'timestamp': '2026-07-01T10:03:00', 'level': 'ERROR', 'message': 'Auth token expired'},\n"
                    "    {'timestamp': '2026-07-01T10:04:00', 'level': 'INFO', 'message': 'User logged in'},\n"
                    "]\n"
                    f"with open(r'{W}/app.log', 'w') as f:\n"
                    "    for entry in logs:\n"
                    "        f.write(json.dumps(entry) + '\\n')\n"
                    "print('Created app.log with', len(logs), 'entries')\n"
                ),
            },
            {
                "thought": "Filter ERROR entries and save to errors.json",
                "action": "python",
                "command": (
                    "import json\n"
                    "errors = []\n"
                    f"with open(r'{W}/app.log') as f:\n"
                    "    for line in f:\n"
                    "        entry = json.loads(line.strip())\n"
                    "        if entry.get('level') == 'ERROR':\n"
                    "            errors.append(entry)\n"
                    f"with open(r'{W}/errors.json', 'w') as f:\n"
                    "    json.dump(errors, f, indent=2)\n"
                    "print(f'Found {len(errors)} ERROR entries')\n"
                    "for e in errors:\n"
                    "    print('  -', e['message'])\n"
                ),
            },
            {
                "thought": "Verify errors.json was created correctly",
                "action": "python",
                "command": (
                    "import json\n"
                    f"with open(r'{W}/errors.json') as f:\n"
                    "    data = json.load(f)\n"
                    "print(f'{len(data)} errors in file:')\n"
                    "for e in data:\n"
                    "    print(f\"  [{e['level']}] {e['message']}\")\n"
                ),
            },
        ],
    },
    {
        "task_id": "api_002",
        "category": "api_interactions",
        "difficulty": "easy",
        "instruction": "POST JSON data to httpbin.org/post and print the echoed json field",
        "steps": [
            {
                "thought": "Use urllib to POST JSON without external dependencies",
                "action": "python",
                "command": (
                    "import urllib.request, json\n"
                    "data = json.dumps({'name': 'traceforge', 'version': '0.1.0', 'active': True}).encode()\n"
                    "req = urllib.request.Request(\n"
                    "    'https://httpbin.org/post',\n"
                    "    data=data,\n"
                    "    headers={'Content-Type': 'application/json'},\n"
                    "    method='POST'\n"
                    ")\n"
                    "resp = urllib.request.urlopen(req, timeout=30)\n"
                    "result = json.loads(resp.read())\n"
                    "print('Status:', resp.status)\n"
                    "print('Echoed json:', json.dumps(result['json'], indent=2))\n"
                ),
            },
        ],
    },
    {
        "task_id": "file_ops_004",
        "category": "file_operations",
        "difficulty": "easy",
        "instruction": "Count lines of code in .py files under project/ and write a summary to stats.txt",
        "steps": [
            {
                "thought": "Create a sample project directory with Python files",
                "action": "python",
                "command": (
                    "import os\n"
                    f"os.makedirs(r'{W}/project', exist_ok=True)\n"
                    f"with open(r'{W}/project/main.py', 'w') as f:\n"
                    "    f.write('def hello():\\n    print(\"hello\")\\n\\nclass App:\\n    def run(self):\\n        hello()\\n')\n"
                    f"with open(r'{W}/project/utils.py', 'w') as f:\n"
                    "    f.write('import os\\n\\ndef get_cwd():\\n    return os.getcwd()\\n\\ndef ensure_dir(p):\\n    os.makedirs(p, exist_ok=True)\\n')\n"
                    "print('Created project/ with 2 Python files')\n"
                ),
            },
            {
                "thought": "Count lines and write summary report",
                "action": "python",
                "command": (
                    "import os\n"
                    f"project_dir = r'{W}/project'\n"
                    "lines = {}\n"
                    "for fn in os.listdir(project_dir):\n"
                    "    if fn.endswith('.py'):\n"
                    "        with open(os.path.join(project_dir, fn)) as fh:\n"
                    "            lines[fn] = len(fh.readlines())\n"
                    "total = sum(lines.values())\n"
                    "report = 'Lines of Code Report\\n' + '='*20 + '\\n'\n"
                    "for fn, c in sorted(lines.items()):\n"
                    "    report += f'{fn}: {c} lines\\n'\n"
                    "report += f'\\nTotal: {total} lines in {len(lines)} files'\n"
                    "print(report)\n"
                    f"with open(r'{W}/stats.txt', 'w') as out:\n"
                    "    out.write(report)\n"
                ),
            },
        ],
    },
]

print("=" * 60)
print("  [TraceForge] DEMO")
print(f"  Recording {len(DEMO_TRAJECTORIES)} sample trajectories")
print("=" * 60)

for t in DEMO_TRAJECTORIES:
    print(f"\n{'-' * 50}")
    print(f"  Task:  {t['task_id']} ({t['category']}, {t['difficulty']})")
    print(f"  Goal:  {t['instruction'][:65]}...")
    print(f"{'-' * 50}")
    record_trajectory(
        task_id=t["task_id"],
        category=t["category"],
        difficulty=t["difficulty"],
        instruction=t["instruction"],
        steps=t["steps"],
        output_file=OUTPUT,
        model_used="demo",
    )

print(f"\n{'=' * 60}")
print(f"  DONE -- {len(DEMO_TRAJECTORIES)} trajectories saved to {OUTPUT}")
print("  Next: run 'traceforge validate' or 'traceforge studio'")
print("=" * 60)
