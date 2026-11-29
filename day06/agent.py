"""Day 6: the Day 5 agent, moved into Microsoft Agent Framework (MAF).

Day 5 wrote the loop by hand: TOOLS schemas, a FUNCTIONS allow-list and a
`for step in range(...)` loop. Here MAF runs the loop. It builds each tool's
schema from the Python function itself (name, docstring, type hints), so the
wrappers below are written for the model to read.

Guardrails: a log of every tool call, secret masking of every tool result
(both in one middleware), and a step limit (MAX_STEPS).

Usage:
    python day06/agent.py
    python day06/agent.py "What failed on the fail/failing-test branch?"
"""

import asyncio
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Annotated

from agent_framework import (
    Agent,
    Content,
    FunctionInvocationContext,
    function_middleware,
    tool,
)
from agent_framework.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv
from pydantic import Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "day02"))
sys.path.insert(0, str(ROOT / "day05"))
import github_tools
from mask_secrets import mask

load_dotenv()

MAX_STEPS = 8  # hard stop on model round trips and tool runs, so a confused agent can't loop (and spend)

SYSTEM_PROMPT = """You are a senior DevOps engineer investigating failed GitHub Actions runs.
Use the tools to look at real data. Use a run ID directly when the user gives one, and only call
list_failed_runs when they don't.
Always state which run ID (and branch, if you know it) the answer is about.
If a tool returns an error, say so plainly and don't fall back to another run.
If more than one run matches, investigate the newest one without asking the user to choose,
and end with one line listing the other matching run IDs.
Base your answer only on what the tools return. If the log does not show the cause, say so.
Answer in plain words with: failing step, cause, evidence (quote the log line), and fix."""


# Wrappers: MAF shows every parameter of a tool to the model. Wrapping the
# Day 5 functions decides exactly what the model may set (no max_lines here).
@tool
def list_failed_runs(
    limit: Annotated[int, Field(description="How many runs to return (1-20).", ge=1, le=20)] = 5,
    branch: Annotated[
        str | None,
        Field(description="Only return runs on this branch, e.g. 'fail/failing-test'. "
              "Set it whenever the user names a branch. Leave it out to search all branches."),
    ] = None,
) -> list[dict]:
    """List the most recent failed GitHub Actions runs in the repo, newest first.
    Returns id, workflow name, branch, time and URL for each run."""
    return github_tools.list_failed_runs(limit, branch)


@tool
def get_failed_job_log(
    run_id: Annotated[int, Field(description="The run id, e.g. 46106667384.")],
) -> str:
    """Get the log of the failed job in one GitHub Actions run, with secrets masked and
    trimmed to the lines just before the error. Use it after you have a run id
    (for example from list_failed_runs) to find out why that run failed."""
    return github_tools.get_failed_job_log(run_id)


# Middleware: MAF calls this around every tool call, so this is where the
# tool-call log lives now (Day 5 printed "->" lines inside its own loop).
# Counts tool runs in this script run. Each round trip that continues the loop
# runs at least one tool, so tool_calls >= MAX_STEPS means a limit was hit.
tool_calls = 0


@function_middleware
async def log_tool_calls(context: FunctionInvocationContext, call_next) -> None:
    global tool_calls
    tool_calls += 1
    print(f"  -> {context.function.name}({dict(context.arguments)})")
    await call_next()  # the real tool runs here; skip this line and it never runs
    # MAF wraps every tool result in a list of Content items; .text is what the model receives.
    # Mask every text item here, so no tool (today's or a future one) can leak a secret to the model.
    masked_result = []
    found = Counter()
    for c in context.result:
        if c.text:
            masked_text, counts = mask(c.text)
            found += counts
            masked_result.append(Content.from_text(masked_text))
        else:
            masked_result.append(c)  # non-text content (e.g. an image): pass through unchanged
    context.result = masked_result  # rebuild the list; never assign a single item back

    chars = sum(len(c.text or "") for c in masked_result)
    print(f"     <- {chars} chars, masked: {dict(found) or 'none'}")


def build_agent() -> Agent:
    client = OpenAIChatCompletionClient(
        model=os.getenv("MODEL_NAME"),
        api_key=os.getenv("MODEL_API_KEY"),
        base_url=os.getenv("MODEL_ENDPOINT"),
        # MAF's default is 40. At the limit it makes one last call with tools off, so worst case is MAX_STEPS + 1.
        function_invocation_configuration={"max_iterations": MAX_STEPS, "max_function_calls": MAX_STEPS},
    )
    return Agent(
        client=client,
        name="ci-triage",
        instructions=SYSTEM_PROMPT,
        tools=[list_failed_runs, get_failed_job_log],
        middleware=[log_tool_calls],
        default_options={"temperature": 0},  # same as Day 5: diagnosis should be repeatable
    )


async def main(question: str) -> None:
    agent = build_agent()
    result = await agent.run(question)  # MAF runs the whole tool loop inside this one call
    # MAF doesn't flag a cut-off answer, so say it ourselves, first, where a skimming reader sees it.
    if tool_calls >= MAX_STEPS:
        print(f"WARNING: stopped at the step limit ({MAX_STEPS}); the answer below may be incomplete.\n")
    print(result.text)


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "Why did the last run fail?"
    print(f"Q: {question}\n")
    asyncio.run(main(question))
