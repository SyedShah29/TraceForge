from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


# -- Pydantic models for structured LLM output ---------------------------------

class TrajectoryStep(BaseModel):
    step: int
    thought: str = Field(description="WHY this step is needed")
    action: str = Field(description="bash | python | api_call | file_write | file_read | browser_*")
    command: str = Field(description="Exact runnable command or Python code")
    observation: str = Field(description="Real expected stdout/stderr output")
    returncode: int = Field(default=0, description="0=success, non-zero=error")


class GeneratedTrajectory(BaseModel):
    task_id: str
    category: str
    difficulty: str
    instruction: str
    trajectory: list[TrajectoryStep]
    success: bool = True
    validated: bool = False


# -- Cost tracking --------------------------------------------------------------

DEEPSEEK_PRICING = {
    "deepseek-v4-flash": {"input": 0.14 / 1_000_000, "output": 0.28 / 1_000_000},
    "deepseek-v4-pro":   {"input": 0.27 / 1_000_000, "output": 1.10 / 1_000_000},
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = DEEPSEEK_PRICING.get(model, DEEPSEEK_PRICING["deepseek-v4-flash"])
    return input_tokens * pricing["input"] + output_tokens * pricing["output"]


# -- LLM Generator -------------------------------------------------------------

class LLMGenerator:
    """
    Generates TraceForge trajectories via DeepSeek V4 Flash.
    Uses instructor + Pydantic for validated structured output with auto-retry.
    """

    DEFAULT_MODEL = "deepseek-v4-flash"
    BASE_URL = "https://api.deepseek.com"

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self.api_key = api_key
        self._client = self._build_client(api_key)

    def _build_client(self, api_key: str):
        try:
            import instructor
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("Run: pip install instructor openai")

        raw = OpenAI(api_key=api_key, base_url=self.BASE_URL)
        return instructor.from_openai(raw, mode=instructor.Mode.JSON)

    def generate(
        self,
        task_id: str,
        instruction: str,
        category: str,
        difficulty: str,
        max_retries: int = 3,
    ) -> tuple[GeneratedTrajectory, dict]:
        """
        Generate a single trajectory. Returns (trajectory, cost_info).
        instructor handles validation retries automatically.
        """
        from traceforge.tasks.prompts import SYSTEM_PROMPT, make_bash_prompt

        user_prompt = make_bash_prompt(task_id, instruction, category, difficulty)

        result, completion = self._client.chat.completions.create_with_completion(
            model=self.model,
            response_model=GeneratedTrajectory,
            max_retries=max_retries,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": user_prompt},
            ],
        )

        usage = completion.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        cost_usd = estimate_cost(self.model, input_tokens, output_tokens)

        cost_info = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_usd": round(cost_usd, 6),
            "model": self.model,
        }
        return result, cost_info

    async def generate_async(
        self,
        task_id: str,
        instruction: str,
        category: str,
        difficulty: str,
        max_retries: int = 3,
    ) -> tuple[GeneratedTrajectory, dict]:
        """Async version for batch generation."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate(task_id, instruction, category, difficulty, max_retries),
        )

    async def batch_generate(
        self,
        tasks: list[dict],
        max_retries: int = 3,
        concurrency: int = 4,
    ) -> list[tuple[GeneratedTrajectory, dict]]:
        """
        Generate multiple trajectories in parallel (limited concurrency).
        tasks: list of dicts with keys task_id, instruction, category, difficulty
        """
        import asyncio
        semaphore = asyncio.Semaphore(concurrency)

        async def _gen(task: dict):
            async with semaphore:
                return await self.generate_async(
                    task["task_id"], task["instruction"],
                    task["category"], task["difficulty"],
                    max_retries,
                )

        return await asyncio.gather(*[_gen(t) for t in tasks])
