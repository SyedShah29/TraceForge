"""
TraceForge CLI â€” the unified command interface.

Commands:
  traceforge record    Record a trajectory from JSON or task ID
  traceforge generate  Auto-generate trajectories via DeepSeek API
  traceforge validate  Replay and validate trajectories
  traceforge studio    Launch the web UI
  traceforge tasks     List available tasks
"""
from __future__ import annotations
import asyncio
import os
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich import print as rprint
from dotenv import load_dotenv

load_dotenv()

app = typer.Typer(
    name="traceforge",
    help="[*] TraceForge - Forge, verify, and ship agent datasets at scale.",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
console = Console()

AMBER = "bold yellow"
DEFAULT_OUTPUT = "data/trajectories.jsonl"


# -- record --------------------------------------------------------------------

@app.command()
def record(
    json_input: Optional[str] = typer.Option(None, "--json", "-j", help="Path to trajectory JSON file or JSON string"),
    task_id: Optional[str] = typer.Option(None, "--task-id", "-t", help="Task ID from prompt bank"),
    output: str = typer.Option(DEFAULT_OUTPUT, "--output", "-o", help="Output JSONL file"),
    executor: str = typer.Option("subprocess", "--executor", "-e", help="Execution backend: subprocess | docker"),
):
    """[bold amber]Record[/bold amber] a trajectory from JSON or task ID."""
    from traceforge.recorder.bash_recorder import record_trajectory, load_from_json
    from traceforge.tasks.prompt_bank import TASK_BY_ID

    console.print("=" * 60); console.print("[yellow][*] TraceForge Recorder[/yellow]"); console.print("=" * 60)

    if json_input:
        src = json_input
        if Path(src).is_file():
            src = Path(src).read_text()
        parsed = load_from_json(src)
        record_trajectory(
            task_id=parsed["task_id"], category=parsed["category"],
            difficulty=parsed["difficulty"], instruction=parsed["instruction"],
            steps=parsed["steps"], output_file=output, executor_backend=executor,
        )
    elif task_id:
        task = TASK_BY_ID.get(task_id)
        if not task:
            console.print(f"[red]Unknown task_id: {task_id}[/red]")
            raise typer.Exit(1)
        console.print(f"[cyan]Task:[/cyan] {task['instruction']}")
        console.print("Paste trajectory JSON, then press [bold]Ctrl+D[/bold] (Ctrl+Z on Windows):")
        parsed = load_from_json(sys.stdin.read())
        record_trajectory(
            task_id=parsed["task_id"], category=parsed["category"],
            difficulty=parsed["difficulty"], instruction=parsed["instruction"],
            steps=parsed["steps"], output_file=output, executor_backend=executor,
        )
    else:
        console.print("[red]Provide --json or --task-id[/red]")
        raise typer.Exit(1)


# -- generate ------------------------------------------------------------------

@app.command()
def generate(
    task_id: Optional[str] = typer.Option(None, "--task-id", "-t", help="Specific task ID to generate"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category"),
    count: int = typer.Option(1, "--count", "-n", help="Number of trajectories to generate"),
    model: str = typer.Option("deepseek-v4-flash", "--model", "-m", help="LLM model to use"),
    output: str = typer.Option(DEFAULT_OUTPUT, "--output", "-o", help="Output JSONL file"),
    executor: str = typer.Option("subprocess", "--executor", "-e", help="Execution backend"),
    api_key: Optional[str] = typer.Option(None, "--api-key", help="DeepSeek API key (or set DEEPSEEK_API_KEY env var)"),
):
    """[bold yellow]Generate[/bold yellow] trajectories automatically via DeepSeek LLM."""
    from traceforge.generator.llm_generator import LLMGenerator
    from traceforge.tasks.prompt_bank import TASKS, TASK_BY_ID
    from traceforge.recorder.bash_recorder import record_trajectory

    key = api_key or os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        console.print("[red]Set DEEPSEEK_API_KEY env var or pass --api-key[/red]")
        raise typer.Exit(1)

    console.print("=" * 60); console.print("[yellow][*] TraceForge Generator[/yellow]"); console.print("=" * 60)
    gen = LLMGenerator(api_key=key, model=model)

    # Select tasks to generate
    if task_id:
        task_pool = [TASK_BY_ID[task_id]] if task_id in TASK_BY_ID else []
    elif category:
        task_pool = [t for t in TASKS if t["category"] == category]
    else:
        task_pool = TASKS

    if not task_pool:
        console.print("[red]No tasks found for the given filter.[/red]")
        raise typer.Exit(1)

    import random
    selected = random.choices(task_pool, k=count)
    total_cost = 0.0

    for i, task in enumerate(selected, 1):
        console.print(f"\n[cyan][{i}/{count}][/cyan] Generating: [bold]{task['task_id']}[/bold]")
        console.print(f"  {task['instruction'][:80]}...")

        try:
            traj, cost_info = gen.generate(
                task_id=task["task_id"],
                instruction=task["instruction"],
                category=task["category"],
                difficulty=task["difficulty"],
            )
            total_cost += cost_info["estimated_usd"]
            steps = [
                {"thought": s.thought, "action": s.action, "command": s.command}
                for s in traj.trajectory
            ]
            record_trajectory(
                task_id=traj.task_id,
                category=traj.category,
                difficulty=traj.difficulty,
                instruction=traj.instruction,
                steps=steps,
                output_file=output,
                executor_backend=executor,
                model_used=model,
                token_cost=cost_info,
            )
            console.print(f"  [green]OK[/green] Saved ({cost_info['input_tokens']}+{cost_info['output_tokens']} tokens, ${cost_info['estimated_usd']:.4f})")
        except Exception as e:
            console.print(f"  [red]FAIL: {e}[/red]")

    console.print("-" * 60)
    console.print(f"[bold]Done.[/bold] Generated {count} trajectories. Total cost: [yellow]${total_cost:.4f}[/yellow]")


# -- validate ------------------------------------------------------------------

@app.command()
def validate(
    file: Optional[str] = typer.Option(None, "--file", "-f", help="JSONL file to validate"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file"),
    task_id: Optional[str] = typer.Option(None, "--task-id", "-t", help="Validate a single task"),
    executor: str = typer.Option("subprocess", "--executor", "-e", help="Execution backend: subprocess | docker"),
    threshold: float = typer.Option(0.85, "--threshold", help="Semantic similarity threshold (0-1)"),
):
    """[bold green]Validate[/bold green] trajectories with semantic observation matching."""
    from traceforge.validator.harness import run_harness
    console.print("=" * 60); console.print("[yellow][*] TraceForge Harness[/yellow]"); console.print("=" * 60)
    run_harness(
        filepath=file, output=output,
        executor_backend=executor,
        semantic_threshold=threshold,
        task_id=task_id,
    )


# -- studio --------------------------------------------------------------------

@app.command()
def studio(
    port: int = typer.Option(8080, "--port", "-p", help="Port to run studio on"),
    host: str = typer.Option("127.0.0.1", "--host", help="Host to bind to"),
):
    """[bold blue]Launch[/bold blue] the TraceForge Studio web UI."""
    import uvicorn
    console.print("=" * 60); console.print("[yellow][*] TraceForge Studio[/yellow]"); console.print("=" * 60)
    console.print(f"  Starting at [bold cyan]http://{host}:{port}[/bold cyan]")
    console.print("  Press [bold]Ctrl+C[/bold] to stop.\n")
    uvicorn.run("traceforge.studio.app:app", host=host, port=port, reload=False)


# -- tasks ---------------------------------------------------------------------

@app.command()
def tasks(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category"),
    difficulty: Optional[str] = typer.Option(None, "--difficulty", "-d", help="Filter by difficulty"),
):
    """[bold]List[/bold] all available tasks in the prompt bank."""
    from traceforge.tasks.prompt_bank import TASKS

    filtered = TASKS
    if category:
        filtered = [t for t in filtered if t["category"] == category]
    if difficulty:
        filtered = [t for t in filtered if t["difficulty"] == difficulty]

    table = Table(title="[*] TraceForge Task Bank", style="dim", header_style="bold yellow")
    table.add_column("Task ID", style="cyan", no_wrap=True)
    table.add_column("Category", style="blue")
    table.add_column("Difficulty")
    table.add_column("Instruction", max_width=60)

    diff_colors = {"easy": "green", "medium": "yellow", "hard": "red"}
    for t in filtered:
        diff = t["difficulty"]
        table.add_row(
            t["task_id"], t["category"].replace("_", " "),
            f"[{diff_colors.get(diff, 'white')}]{diff}[/{diff_colors.get(diff, 'white')}]",
            t["instruction"][:80],
        )

    console.print(table)
    console.print(f"\n[dim]{len(filtered)} tasks total[/dim]")


if __name__ == "__main__":
    app()

