"""Day 5: let the model call the GitHub tools itself.

The model only ever sees TOOLS: a JSON description of each function (name,
what it does, parameters). It replies "call list_failed_runs(limit=5)";
our code looks the name up in FUNCTIONS, runs it, and sends the result back.

The "conversation" is just the `messages` list below, built in memory for one
run of the script. Nothing is saved; the next run starts empty.

Usage:
    python day05/agent.py
    python day05/agent.py "What failed on the fail/failing-test branch?"
"""

import json
import os
import sys
from pathlib import Path

import httpx
from github_tools import get_failed_job_log, list_failed_runs

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "day02"))
from llm import _get_client

MAX_STEPS = 5  # hard stop, so a confused model cannot loop (and spend) forever

SYSTEM_PROMPT = """You are a senior DevOps engineer investigating failed GitHub Actions runs.
Use the tools to look at real data. uses a run ID directly when the user gives one, and only calls list_failed_runs when they don't,
always states which run ID (and branch, if it knows it) the answer is about,
says so plainly if a tool returns an error, and doesn't fall back to another run.
Base your answer only on what the tools return. If the log does not show the cause, say so.
Answer in plain words with: failing step, cause, evidence (quote the log line), and fix."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_failed_runs",
            "description": "List the most recent failed GitHub Actions runs in the repo, newest first. "
            "Returns id, workflow name, branch, time and URL for each run.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "How many runs to return (1-20). Default 5."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_failed_job_log",
            "description": "Get the log of the failed job in one GitHub Actions run, with secrets masked "
            "and trimmed to the lines just before the error. Use it after you have a run id "
            "(for example from list_failed_runs) to find out why that run failed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "run_id": {"type": "integer", "description": "The run id, e.g. 46106667384."}
                },
                "required": ["run_id"],
            },
        },
    },
]

# The model sends back a tool name as text; this maps it to the real function.
# Only names in this dict can ever run: the model cannot call anything else.
FUNCTIONS = {
    "list_failed_runs": list_failed_runs,
    "get_failed_job_log": get_failed_job_log,
}


def call_tool(name: str, args: dict) -> str:
    """Run one tool the model asked for, and return its result as text for the model."""
    if name not in FUNCTIONS:
        return f"Error: unknown tool {name!r}. Available: {', '.join(FUNCTIONS)}"
    try:
        return json.dumps(FUNCTIONS[name](**args))
    except (httpx.HTTPError, TypeError) as e:
        return f"Error running {name}: {e}"


def run(question: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for step in range(1, MAX_STEPS + 1):
        response = _get_client().chat.completions.create(
            model=os.getenv("MODEL_NAME"),
            messages=messages,
            tools=TOOLS,
            temperature=0,
        )
        msg = response.choices[0].message
        usage = response.usage
        print(f"[step {step}] tokens in: {usage.prompt_tokens} | out: {usage.completion_tokens}")

        if not msg.tool_calls:  # no tool request = the model has its answer
            return msg.content or ""

        # Keep the model's request in the history, then answer every tool call in it.
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments or "{}")  # arguments arrive as a JSON string
            print(f"  -> {name}({args})")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": call_tool(name, args)})

    return f"Stopped: step limit ({MAX_STEPS}) reached without an answer."


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "Why did the last run fail?"
    print(f"Q: {question}\n")
    print("\n" + run(question))
