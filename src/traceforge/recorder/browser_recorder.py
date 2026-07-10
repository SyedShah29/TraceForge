from __future__ import annotations
import asyncio
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TRAJECTORY_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "trajectories.jsonl"
TRACES_DIR = Path(__file__).resolve().parent.parent.parent / "traces"


async def run_browser_trajectory(
    task_id: str,
    instruction: str,
    steps: list[dict],
    headless: bool = True,
    output_file: str | Path | None = None,
) -> dict:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("[ERROR] playwright not installed. Run: pip install playwright && playwright install chromium")
        sys.exit(1)

    trajectory: list[dict] = []
    all_success = True

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context()
        page = await context.new_page()

        trace_path = TRACES_DIR / f"{task_id}_trace.zip"
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        await context.tracing.start(screenshots=True, snapshots=True, sources=True)

        for i, step in enumerate(steps):
            action = step.get("action", "")
            command = step.get("command", "")
            thought = step.get("thought", "")
            step_record = {
                "step": i + 1,
                "thought": thought,
                "action": action,
                "command": command,
                "observation": "",
                "returncode": 0,
                "screenshot_b64": None,
            }

            try:
                if action == "browser_navigate":
                    await page.goto(command.strip(), wait_until="domcontentloaded", timeout=30000)
                    title = await page.title()
                    step_record["observation"] = f"Navigated to {command.strip()}\nPage title: {title}"

                elif action == "browser_click":
                    await page.click(command.strip(), timeout=10000)
                    step_record["observation"] = f"Clicked: {command.strip()}"

                elif action == "browser_type":
                    parts = command.split("|||", 1)
                    selector = parts[0].strip()
                    text = parts[1].strip() if len(parts) > 1 else ""
                    await page.fill(selector, text, timeout=10000)
                    step_record["observation"] = f"Typed '{text}' into {selector}"

                elif action == "browser_scrape":
                    cfg = json.loads(command) if command.strip().startswith("{") else {"selector": command.strip()}
                    selector = cfg.get("selector", "body")
                    extract = cfg.get("extract", "text")
                    elements = await page.query_selector_all(selector)
                    results = []
                    for el in elements:
                        if extract == "text":
                            results.append((await el.inner_text()).strip())
                        elif extract == "href":
                            results.append(await el.get_attribute("href") or "")
                        elif extract == "all":
                            results.append({"text": (await el.inner_text()).strip(), "href": await el.get_attribute("href") or ""})
                    step_record["observation"] = json.dumps(results, ensure_ascii=False)

                elif action == "file_write":
                    cfg = json.loads(command)
                    fpath = Path(cfg["path"].replace("~/", str(Path.home()) + "/"))
                    fpath.parent.mkdir(parents=True, exist_ok=True)
                    fpath.write_text(cfg["content"], encoding="utf-8")
                    step_record["observation"] = f"Wrote {len(cfg['content'])} chars to {cfg['path']}"

                else:
                    step_record["observation"] = f"Unknown browser action: {action}"
                    step_record["returncode"] = 1

                # Capture screenshot for every browser step
                screenshot_bytes = await page.screenshot()
                step_record["screenshot_b64"] = base64.b64encode(screenshot_bytes).decode("utf-8")

            except Exception as e:
                step_record["observation"] = f"Error: {e}"
                step_record["returncode"] = 1
                all_success = False
                print(f"  [ERROR] Step {i+1}: {e}")

            rc_sym = "OK" if step_record["returncode"] == 0 else "FAIL"
            print(f"  [{rc_sym}] Step {i+1} {action}")
            trajectory.append(step_record)

        await context.tracing.stop(path=str(trace_path))
        await browser.close()

    import platform
    record = {
        "task_id": task_id,
        "category": "browser_workflows",
        "difficulty": steps[0].get("difficulty", "medium") if steps else "medium",
        "instruction": instruction,
        "model_used": "manual",
        "trajectory": trajectory,
        "success": all_success,
        "validated": False,
        "quality_score": None,
        "token_cost": {"input_tokens": 0, "output_tokens": 0, "estimated_usd": 0.0},
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.system() + " " + platform.release(),
            "python": platform.python_version(),
            "executor": "playwright-chromium",
            "working_dir": "~/workspace",
        },
        "trace_file": str(trace_path),
    }

    out_path = Path(output_file) if output_file else TRAJECTORY_FILE
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\n  OK Saved browser trajectory '{task_id}' -> {out_path}")
    print(f"  OK Playwright trace -> {trace_path}")
    return record


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TraceForge Browser Recorder")
    parser.add_argument("--json", type=str, help="Trajectory JSON string or file path")
    parser.add_argument("--task-id", type=str, help="Task ID from prompt bank")
    parser.add_argument("--output", type=str, help="Output JSONL file")
    parser.add_argument("--headed", action="store_true", help="Run browser in headed mode")
    args = parser.parse_args()

    def _load(json_str: str) -> dict:
        data = json.loads(json_str)
        steps = [{"thought": s.get("thought", ""), "action": s.get("action", ""), "command": s.get("command", "")}
                 for s in data.get("trajectory", [])]
        return {"task_id": data["task_id"], "instruction": data["instruction"],
                "difficulty": data.get("difficulty", "medium"), "steps": steps}

    if args.json:
        src = args.json if not Path(args.json).is_file() else Path(args.json).read_text()
        parsed = _load(src)
    elif args.task_id:
        from traceforge.tasks.prompt_bank import TASK_BY_ID
        task = TASK_BY_ID.get(args.task_id)
        if not task:
            print(f"Unknown task_id: {args.task_id}")
            sys.exit(1)
        print(f"Task: {task['instruction']}")
        print("Paste trajectory JSON, then press Ctrl+D (Ctrl+Z on Windows):")
        parsed = _load(sys.stdin.read())
    else:
        parser.print_help()
        sys.exit(0)

    asyncio.run(run_browser_trajectory(
        task_id=parsed["task_id"],
        instruction=parsed["instruction"],
        steps=parsed["steps"],
        headless=not args.headed,
        output_file=args.output,
    ))
