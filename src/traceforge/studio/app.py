from __future__ import annotations
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from traceforge.validator.harness import load_trajectories, save_trajectories

DATA_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "trajectories.jsonl"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

app = FastAPI(title="TraceForge Studio", version="0.1.0")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _load() -> list[dict]:
    return load_trajectories(DATA_FILE)


# -- Routes --------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    records = _load()
    stats = {
        "total": len(records),
        "valid": sum(1 for r in records if r.get("validated")),
        "invalid": sum(1 for r in records if not r.get("validated")),
        "categories": {},
        "difficulties": {"easy": 0, "medium": 0, "hard": 0},
        "avg_quality": None,
        "total_cost_usd": sum(r.get("token_cost", {}).get("estimated_usd", 0) for r in records)
    }
    quality_scores = [r["quality_score"] for r in records if r.get("quality_score") is not None]
    if quality_scores:
        stats["avg_quality"] = round(sum(quality_scores) / len(quality_scores), 3)
    for r in records:
        cat = r.get("category", "unknown")
        stats["categories"][cat] = stats["categories"].get(cat, 0) + 1
        diff = r.get("difficulty", "")
        if diff in stats["difficulties"]:
            stats["difficulties"][diff] += 1

    return templates.TemplateResponse(
        request=request, name="index.html", context={"records": records, "stats": stats}
    )


@app.get("/trajectory/{task_id}", response_class=HTMLResponse)
async def trajectory_detail(request: Request, task_id: str):
    records = _load()
    record = next((r for r in records if r.get("task_id") == task_id), None)
    if not record:
        return HTMLResponse(f"<h1>Task '{task_id}' not found</h1>", status_code=404)
    return templates.TemplateResponse(request=request, name="trajectory.html", context={"record": record})


@app.get("/api/trajectories")
async def api_trajectories(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    validated: Optional[bool] = None,
    min_quality: Optional[float] = None,
):
    records = _load()
    if category:
        records = [r for r in records if r.get("category") == category]
    if difficulty:
        records = [r for r in records if r.get("difficulty") == difficulty]
    if validated is not None:
        records = [r for r in records if r.get("validated") == validated]
    if min_quality is not None:
        records = [r for r in records if (r.get("quality_score") or 0) >= min_quality]
    # Strip screenshot data from API listing for performance
    clean = []
    for r in records:
        rc = dict(r)
        for step in rc.get("trajectory", []):
            step.pop("screenshot_b64", None)
        clean.append(rc)
    return clean


@app.get("/api/stats")
async def api_stats():
    records = _load()
    quality_scores = [r["quality_score"] for r in records if r.get("quality_score") is not None]
    total_cost = sum(
        r.get("token_cost", {}).get("estimated_usd", 0) for r in records
    )
    return {
        "total": len(records),
        "valid": sum(1 for r in records if r.get("validated")),
        "invalid": sum(1 for r in records if not r.get("validated")),
        "avg_quality": round(sum(quality_scores) / len(quality_scores), 4) if quality_scores else None,
        "total_cost_usd": round(total_cost, 6),
        "categories": {cat: sum(1 for r in records if r.get("category") == cat)
                       for cat in set(r.get("category", "") for r in records)},
    }


@app.get("/export/jsonl")
async def export_jsonl(min_quality: float = 0.0, category: Optional[str] = None):
    records = _load()
    if category:
        records = [r for r in records if r.get("category") == category]
    if min_quality > 0:
        records = [r for r in records if (r.get("quality_score") or 0) >= min_quality]

    def _stream():
        for r in records:
            yield json.dumps(r, ensure_ascii=False) + "\n"

    return StreamingResponse(
        _stream(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": "attachment; filename=traceforge_export.jsonl"},
    )


@app.post("/api/validate/{task_id}")
async def api_validate(task_id: str, executor: str = "subprocess"):
    from traceforge.validator.harness import replay_and_validate
    records = _load()
    record = next((r for r in records if r.get("task_id") == task_id), None)
    if not record:
        return {"error": f"Task '{task_id}' not found"}
    passed = replay_and_validate(record, executor_backend=executor)
    save_trajectories(records, DATA_FILE)
    return {"task_id": task_id, "validated": passed, "quality_score": record.get("quality_score")}


@app.post("/api/generate_custom")
async def api_generate_custom(
    instruction: str = Form(...),
    category: str = Form("scripting"),
    difficulty: str = Form("medium"),
    api_key: Optional[str] = Form(None)
):
    import os
    import time
    from traceforge.generator.llm_generator import LLMGenerator
    from traceforge.recorder.bash_recorder import record_trajectory
    from traceforge.validator.harness import replay_and_validate

    key = api_key or os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        return HTMLResponse("<h1>Error: Missing API Key</h1><p>Please set DEEPSEEK_API_KEY or provide it in the form.</p>", status_code=400)

    task_id = f"custom_{int(time.time())}"
    gen = LLMGenerator(api_key=key)

    try:
        traj, cost_info = await gen.generate_async(
            task_id=task_id,
            instruction=instruction,
            category=category,
            difficulty=difficulty,
        )
    except Exception as e:
        return HTMLResponse(f"<h1>Generation Failed</h1><p>{e}</p>", status_code=500)

    steps = [{"thought": s.thought, "action": s.action, "command": s.command} for s in traj.trajectory]

    # Record and execute the generated steps
    record_trajectory(
        task_id=traj.task_id,
        category=traj.category,
        difficulty=traj.difficulty,
        instruction=traj.instruction,
        steps=steps,
        output_file=DATA_FILE,
        executor_backend="subprocess",
        model_used=gen.model,
        token_cost=cost_info,
    )

    # Load and validate
    records = _load()
    record = next((r for r in records if r.get("task_id") == task_id), None)
    if record:
        replay_and_validate(record, executor_backend="subprocess")
        save_trajectories(records, DATA_FILE)

    return RedirectResponse(url=f"/trajectory/{task_id}", status_code=303)
