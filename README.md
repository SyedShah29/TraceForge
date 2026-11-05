<div align="center">
  <img src="assets/banner.svg" alt="TraceForge — forge, verify, and ship agent datasets at scale" width="100%">
</div>

<div align="center">

**Forge, verify, and ship agent datasets at scale.**

[![CI](https://github.com/SyedShah29/TraceForge/actions/workflows/ci.yml/badge.svg)](https://github.com/SyedShah29/TraceForge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-34d399.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab.svg)](https://www.python.org/)
[![DeepSeek](https://img.shields.io/badge/generation-DeepSeek-f59e0b.svg)](https://www.deepseek.com/)
[![FastAPI](https://img.shields.io/badge/studio-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)

Designed and built by **Syed Hasaan Shah**.

</div>

---

TraceForge is a trajectory factory for supervised fine-tuning data. It turns a
bank of operating-system and API tasks into executed, evidence-captured agent
trajectories, then replays and scores them before exporting clean JSONL. Every
step records the thought, the exact command, the real stdout/stderr, the exit
code, the latency, and — for browser work — a screenshot.

The pipeline is intentionally linear and inspectable:

```text
task bank → LLM generation → sandboxed execution → schema + semantic validation → JSONL / Studio
```

---

## Why TraceForge

- **Generate at scale** — one command produces any number of trajectories from a
  curated task bank, with structured output enforced by Pydantic.
- **Execute for real** — commands actually run; observations are captured from
  the process, never synthesized.
- **Validate semantically** — cosine similarity over sentence embeddings replaces
  brittle string equality, with structural JSON comparison when the payload is
  machine-readable.
- **Choose your isolation** — a fast subprocess backend or a fresh
  `python:3.11-alpine` container per step.
- **See the dataset** — a local Studio shows quality, categories, difficulty,
  cost, and per-step evidence, and exports filtered JSONL.
- **Know the cost** — token usage is recorded per trajectory and converted to an
  estimated dollar cost.

---

## Features

### Generation
- `LLMGenerator` (`src/traceforge/generator/llm_generator.py`) calls DeepSeek
  through the OpenAI-compatible API at `https://api.deepseek.com`, using
  `instructor` to coerce responses into `GeneratedTrajectory` with automatic
  validation retries.
- `estimate_cost` converts prompt/completion tokens into USD using a per-model
  pricing table.
- `batch_generate` runs generation concurrently behind a semaphore.
- The CLI selects tasks by ID, category, or the whole bank
  (`traceforge generate`).

### Execution
- `SubprocessExecutor` runs `python -c` or a platform shell (`cmd /c` on
  Windows, `bash -c` elsewhere), capturing stdout, stderr, return code, and
  latency.
- `DockerExecutor` runs each step in `python:3.11-alpine` with a memory limit,
  `--rm` cleanup, and bridge networking.
- `get_executor` resolves the backend by name, so `--executor subprocess|docker`
  works uniformly across the CLI.

### Recording
- `record_trajectory` executes a step list and writes a schema-v2 record with
  environment metadata, success state, and per-step evidence.
- `browser_recorder.py` drives Playwright, captures a base64 screenshot per
  step, and writes a Playwright trace archive.
- Browser actions are recorded through a dedicated action vocabulary rather than
  being forced through the shell.

### Validation
- `validate_schema` checks required fields, categories, difficulties, and action
  types.
- `replay_and_validate` re-executes each runnable step and compares exit codes.
- `SemanticChecker` scores observations with `all-MiniLM-L6-v2` embeddings
  (local, CPU); JSON payloads are compared structurally with `DeepDiff`.
- Each step receives `semantic_score` and `latency_ms`; each trajectory receives
  `validated` and a mean `quality_score`.

### Studio
- `traceforge studio` starts a FastAPI + Jinja2 dashboard on `127.0.0.1:8080`.
- Routes: `/`, `/trajectory/{task_id}`, `/api/trajectories`, `/api/stats`,
  `/export/jsonl`, `/api/validate/{task_id}`, `/api/generate_custom`.
- Filtering by category, difficulty, validation state, and minimum quality;
  export streams NDJSON.

### Task bank
- 39 tasks across five categories:
  - `file_operations` — 8
  - `scripting` — 10
  - `api_interactions` — 10
  - `browser_workflows` — 8
  - `desktop_workflows` — 3
- `traceforge tasks` lists and filters the bank.

---

## Architecture

```mermaid
flowchart LR
    TB["Task bank<br/>39 tasks · 5 categories"] --> GEN["LLM generator<br/>DeepSeek + instructor"]
    GEN --> REC["Recorder<br/>step executor"]
    REC --> SUB["Subprocess executor"]
    REC --> DOC["Docker executor"]
    REC --> BR["Playwright recorder<br/>screenshots + trace"]
    SUB --> JSONL["data/trajectories.jsonl"]
    DOC --> JSONL
    BR --> JSONL
    JSONL --> VAL["Validator<br/>schema · replay · embeddings · DeepDiff"]
    VAL --> JSONL
    JSONL --> ST["Studio<br/>FastAPI + Jinja2"]
    ST --> EXP["Filtered JSONL export"]
```

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.11+ |
| CLI | Typer, Rich |
| Contracts | Pydantic v2 |
| Generation | DeepSeek API, OpenAI client, Instructor |
| Execution | subprocess, Docker SDK |
| Browser | Playwright (Chromium) |
| Validation | sentence-transformers (`all-MiniLM-L6-v2`), NumPy, DeepDiff |
| Studio | FastAPI, Uvicorn, Jinja2 |
| Config | python-dotenv |

---

## Quick start

```bash
git clone https://github.com/SyedShah29/TraceForge.git
cd TraceForge

python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -e .
playwright install chromium      # only needed for browser tasks

export DEEPSEEK_API_KEY=your_key_here   # Windows: set DEEPSEEK_API_KEY=...
```

Generate, validate, and inspect:

```bash
traceforge tasks
python run_demo.py
traceforge validate
traceforge studio --port 8080
```

`run_demo.py` records five sample trajectories into
`data/trajectories.jsonl` without needing an API key, using the local executors.

---

## Usage

```bash
# Generate five trajectories from the scripting category
traceforge generate --category scripting --count 5

# Generate a specific task three times with Docker isolation
traceforge generate --task-id script_003 --count 3 --executor docker

# Replay everything with a stricter semantic threshold
traceforge validate --threshold 0.90

# Validate one task
traceforge validate --task-id file_ops_005

# Record a trajectory supplied as JSON
traceforge record --json trajectory.json

# Filter the task bank
traceforge tasks --category api_interactions --difficulty hard
```

The validator writes results back into the same JSONL record:

```json
{
  "task_id": "script_003",
  "validated": true,
  "quality_score": 0.9821,
  "trajectory": [
    {
      "step": 1,
      "action": "python",
      "command": "…",
      "observation": "…",
      "returncode": 0,
      "semantic_score": 0.9821,
      "latency_ms": 142
    }
  ]
}
```

---

## Project layout

```text
src/traceforge/
├── cli.py                 # record · generate · validate · studio · tasks
├── executor/              # subprocess and Docker backends
├── generator/             # DeepSeek structured generation + cost model
├── recorder/              # step execution and Playwright capture
├── tasks/                 # schema v2, prompt templates, 39-task bank
├── validator/             # schema, replay harness, semantic/structural scoring
└── studio/                # FastAPI app and Jinja2 templates
run_demo.py                # five recorded sample trajectories
data/                      # JSONL dataset output
```

---

## Author

Built end-to-end by **Syed Hasaan Shah**.

---

## License

Released under the [MIT License](LICENSE).
