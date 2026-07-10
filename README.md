<p align="center">
  <img src="https://img.shields.io/badge/TraceForge-0.1.0-F59E0B?style=for-the-badge&labelColor=0D0D0D" alt="TraceForge"/>
</p>

<h1 align="center">⚡ TraceForge</h1>

<p align="center">
  <strong>Forge, verify, and ship agent datasets at scale.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/DeepSeek-V4_Flash-F59E0B?style=flat-square" />
  <img src="https://img.shields.io/badge/Docker-Alpine_55MB-2496ED?style=flat-square&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/Semantic-Validation-22C55E?style=flat-square" />
  <img src="https://img.shields.io/badge/Studio-Web_UI-3B82F6?style=flat-square" />
  <img src="https://img.shields.io/badge/Tasks-43_Across_5_Categories-FF6F00?style=flat-square" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" />
</p>

<p align="center">
  <a href="#-quick-start"><strong>Quick Start</strong></a> ·
  <a href="#-architecture"><strong>Architecture</strong></a> ·
  <a href="#-novelties"><strong>Novelties</strong></a> ·
  <a href="#-cli-reference"><strong>CLI</strong></a> ·
  <a href="#-studio"><strong>Studio</strong></a>
</p>

---

## What is TraceForge?

TraceForge is a **production-grade agent trajectory factory** for building SFT (supervised fine-tuning) datasets. You give it tasks; it generates, executes, validates, and packages agent trajectories into clean, quality-scored JSONL datasets.

```
Task → DeepSeek generates steps → Executor runs them → Semantic validator scores → Studio visualizes
```

---

## 🚀 Quick Start

```bash
# 1. Clone and install
git clone https://github.com/YOUR_USERNAME/traceforge.git
cd traceforge
pip install -r requirements.txt

# 2. (Optional) Install Playwright for browser tasks
playwright install chromium

# 3. Run the demo — records 5 sample trajectories
python run_demo.py

# 4. Validate them with semantic scoring
traceforge validate

# 5. Launch the web dashboard
traceforge studio
```

---

## ✨ Novelties

TraceForge ships 5 innovations over conventional trajectory tools:

### 1 — Sandboxed Execution
Each trajectory step runs in an **isolated environment**. Default: fresh `tempfile.TemporaryDirectory` per step. Upgrade to Docker (`python:3.11-alpine`, 55 MB, auto-deleted with `--rm`) for harder isolation.

```bash
traceforge validate --executor docker
```

### 2 — LLM Auto-Generation (DeepSeek V4 Flash)
One command generates N trajectories via **DeepSeek V4 Flash** (~$0.49 per 500 trajectories). Uses `instructor` + Pydantic for validated structured JSON output with automatic retry.

```bash
export DEEPSEEK_API_KEY=your_key
traceforge generate --model deepseek-v4-flash --count 20
traceforge generate --category scripting --count 10
```

Cost tracking is embedded in each trajectory's metadata.

### 3 — Semantic Observation Validation
Replaces brittle exact-string-equality with **cosine similarity** using `all-MiniLM-L6-v2` (local, ~80 MB, ~5 ms/pair). JSON outputs get structural diff via `deepdiff`. Each step gets a `semantic_score` (0–1) and trajectories get a `quality_score`.

```bash
traceforge validate --threshold 0.85   # default
traceforge validate --threshold 0.90   # strict
```

### 4 — Multi-Modal + Multi-OS
- **Windows, Linux, macOS** — shell auto-detected, paths cross-platform
- **Browser steps** capture a **base64 screenshot** per step, stored in the trajectory for multimodal SFT
- **43 tasks** across 5 categories including new `desktop_workflows`
- Schema v2 adds `screenshot_b64`, `latency_ms`, `quality_score`, `token_cost`, `model_used`

### 5 — TraceForge Studio
Local web dashboard at `http://localhost:8080`:

- **Dashboard**: stat tiles, category + difficulty charts, full trajectory table
- **Trajectory Detail**: step-by-step inspector with command, observation diff, screenshots
- **Export**: filtered JSONL download by quality threshold and category
- **REST API**: `/api/trajectories`, `/api/stats`, `/api/validate/{task_id}`

```bash
traceforge studio --port 8080
```

---

## 🏗️ Architecture

```
traceforge/
│
├── executor/               # Execution backends
│   ├── sandbox.py          #   Abstract base (SandboxExecutor)
│   ├── subprocess_executor.py  # Isolated tempdir — zero overhead
│   └── docker_executor.py  #   python:3.11-alpine, --rm, 55 MB
│
├── generator/              # LLM-powered generation
│   └── llm_generator.py    #   DeepSeek + instructor + Pydantic
│
├── validator/              # Enhanced validation
│   ├── harness.py          #   Orchestrator
│   ├── semantic_checker.py #   Cosine similarity + deepdiff
│   └── schema_validator.py #   Schema v2 field checks
│
├── tasks/                  # Task definitions
│   ├── schema.py           #   v2 schema + action types
│   ├── prompt_bank.py      #   43 tasks across 5 categories
│   └── prompts.py          #   System + task prompt templates
│
├── recorder/               # Step executors
│   ├── bash_recorder.py    #   Python/bash + latency tracking
│   └── browser_recorder.py #   Playwright + screenshot capture
│
├── studio/                 # Web UI
│   ├── app.py              #   FastAPI + Jinja2
│   └── templates/          #   Dark amber dashboard
│       ├── base.html
│       ├── index.html
│       └── trajectory.html
│
└── cli.py                  # Unified CLI (typer + rich)
```

---

## 📋 CLI Reference

```bash
traceforge --help

# Commands:
#   record    Record a trajectory from JSON or task ID
#   generate  Auto-generate trajectories via DeepSeek LLM
#   validate  Replay and validate with semantic scoring
#   studio    Launch the web UI
#   tasks     List available tasks in the prompt bank
```

### Generate

```bash
# Generate 5 trajectories from the scripting category
traceforge generate --category scripting --count 5 --model deepseek-v4-flash

# Generate a specific task
traceforge generate --task-id api_001 --count 3

# Use Docker for execution isolation
traceforge generate --count 10 --executor docker
```

### Validate

```bash
# Validate all (subprocess, threshold 0.85)
traceforge validate

# Strict threshold with Docker
traceforge validate --threshold 0.90 --executor docker

# Single task
traceforge validate --task-id script_003
```

### Record (manual)

```bash
# From a JSON file
traceforge record --json trajectory.json

# Interactive (paste LLM output)
traceforge record --task-id file_ops_003
```

### Tasks

```bash
traceforge tasks
traceforge tasks --category api_interactions
traceforge tasks --difficulty hard
```

---

## 📄 Schema v2

```json
{
  "task_id": "script_003",
  "category": "scripting",
  "difficulty": "medium",
  "instruction": "Parse a JSON log file...",
  "model_used": "deepseek-v4-flash",
  "trajectory": [
    {
      "step": 1,
      "thought": "Create sample log file with mixed levels",
      "action": "python",
      "command": "import json\nlogs = [...]\n...",
      "observation": "Created app.log with 5 entries",
      "returncode": 0,
      "semantic_score": 0.9823,
      "latency_ms": 142,
      "screenshot_b64": null
    }
  ],
  "success": true,
  "validated": true,
  "quality_score": 0.961,
  "token_cost": {
    "input_tokens": 3102,
    "output_tokens": 1847,
    "estimated_usd": 0.000951
  },
  "timestamp": "2026-07-09T19:00:00.000000+00:00",
  "environment": {
    "os": "Windows 11",
    "python": "3.11.9",
    "executor": "subprocess",
    "working_dir": "~/workspace"
  }
}
```

---

## 💰 Cost

| Operation | Cost |
|---|---|
| 500 trajectories (DeepSeek V4 Flash) | **~$0.49** |
| Sandbox (local Docker alpine) | **$0** |
| Semantic validation (local MiniLM) | **$0** |
| Studio (self-hosted) | **$0** |
| **Monthly total at scale** | **< $5** |

---

## 📊 Task Categories (43 tasks)

| Category | Tasks | Examples |
|---|---|---|
| `file_operations` | 8 | compress logs, deduplicate by MD5, diff directories |
| `scripting` | 10 | CSV stats, log filtering, file watcher, chart generation |
| `api_interactions` | 10 | GitHub API, paginated requests, retry-with-backoff |
| `browser_workflows` | 8 | Hacker News scrape, Wikipedia extract, full pagination |
| `desktop_workflows` | 3 | screenshot, Notepad interaction, terminal capture |

---

## 📄 License

MIT — use freely for research, SFT training, and agent benchmarking.

---

<p align="center">
  <strong>TraceForge</strong> — <em>Where agent intelligence gets forged.</em>
</p>
