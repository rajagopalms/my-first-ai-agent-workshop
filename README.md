# CI triage agent and Azure alert digest

An AI agent that diagnoses failed GitHub Actions runs on its own, and a pipeline that turns a day of Azure Monitor alerts into one readable digest. Built in Python over a 14-day workshop, one small step a day, from "what is an LLM?" to an event-driven agent.

- **Break a build** and within seconds a comment appears on the commit: the failing step, the cause, the log line that proves it, a fix, a past fix if one matches, and a confidence level.
- **Click Run workflow** and 15 alerts become one GitHub issue: what needs action, what is running out, what recovered on its own, and what can be ignored.

## How it works

```mermaid
flowchart LR
    subgraph trigger1["Trigger 1: a failed CI run"]
        push["git push"] --> ci["ci workflow fails"]
        ci -->|workflow_run| agent["Triage agent<br/>Microsoft Agent Framework<br/>step limit 8"]
        agent --> t1["list_failed_runs"]
        agent --> t2["get_failed_job_log<br/>secrets masked"]
        agent --> t3["search_past_fixes<br/>13 notes, embeddings"]
        agent --> comment["Commit comment:<br/>cause, evidence, fix, confidence"]
    end
    subgraph trigger2["Trigger 2: Azure Monitor alerts"]
        run["Run workflow<br/>(cron in production)"] --> classify["Classify each alert"]
        classify --> group["Pair recoveries,<br/>group in code"]
        group --> issue["GitHub issue:<br/>one digest"]
    end
    model[("Azure AI Foundry<br/>gpt-4.1-mini")]
    agent -.-> model
    classify -.-> model
```

**Triage agent** ([day08/agent.py](day08/agent.py), [triage.yml](.github/workflows/triage.yml)). When the `ci` workflow fails, `workflow_run` starts the agent with the exact run ID. The model decides which tools to call and in what order; the code only gives it three read-only tools and a step limit. Its answer is checked for the expected labels before it is posted.

**Alert digest** ([day11/digest.py](day11/digest.py), [alert-digest.yml](.github/workflows/alert-digest.yml)). A pipeline, not an agent: the steps never change, so code runs them in order. The model does one thing, deciding each alert's class (Information, Action needed, Capacity warning) and a one-line action. Code reads the resource and the numbers, pairs each recovery with the problem it ends, groups the rows and writes the issue.

> Use an agent where the path is unknown, a pipeline where it is fixed.

## Guardrails

| Risk | What stops it |
|---|---|
| The agent changes something | All tools are read-only. It writes one thing: a comment or an issue. A person applies every fix. |
| Secrets reach the model | Every tool result is masked first (GitHub tokens, JWTs, connection strings, `*_KEY=` values, private keys, emails). |
| A confused agent loops and spends | Step limit of 8 model round trips; the answer is marked if the limit was hit. |
| A made-up diagnosis | Every answer has an `Evidence:` line from the log (checked before posting). Confidence comes from the past-fix match score, set in code, not by the model. |
| Untrusted code runs with secrets | `triage.yml` checks out `main` only, never the failed branch. |
| Too many permissions | Each workflow gets only what it needs: triage `contents: write` (commit comments), digest `issues: write`. |
| Prompt changes break quality | Prompts are files in the repo and are tested: 5 triage cases run in CI on every push; the alert classifier has an eval (`day10/eval_alerts.py`, 15/15). |
| An alert disappears from the digest | A reply the code cannot validate goes to the top of the digest for a person to read, never dropped. |

## Cost

| Item | Cost |
|---|---|
| Days 1 to 3 (Ollama, llama3.2 on the laptop) | ₹0 |
| One alert digest or one classifier eval (15 alerts, about 23k tokens) | about ₹1 (USD 0.01) |
| GitHub Actions | free on a public repo |

A USD 6 budget alert warns about spend (it does not stop it), and each model deployment has a quota of 10K tokens per minute, so a runaway loop cannot run up a bill. Infrastructure is in Terraform ([infra/main.tf](infra/main.tf)); `az group delete -n rg-ai-lab` removes all of it.

## Limits

- **Sample data.** The 15 alerts are synthetic (common alert schema, made-up names). The digest does not yet read the Azure Monitor alerts API.
- **Small memory.** Past-fix search covers 13 notes. An unknown failure gets low confidence, and the suggested fix may be wrong; that is what the confidence line is for.
- **Logs are trimmed** to the 80 lines up to the last `##[error]` before the model sees them. A cause far above the error can be missed.
- **Temperature 0 is not fully repeatable** on Azure: wording changes between runs, classes and causes have stayed the same in testing.
- **Comments on commits only**, not yet on the pull request.

## What was built, day by day

| Day | Folder | What it adds |
|---|---|---|
| 1 | [day01](day01/) | First model call, tokens printed |
| 2 | [day02](day02/) | Prompting, secret masking, fetching failed logs with `gh` |
| 3 | [day03](day03/), [prompts](prompts/) | Structured JSON triage from a prompt file, with a validator |
| 4 | [tests](tests/), [infra](infra/) | Prompt tests in CI; Azure AI Foundry with Terraform |
| 5 | [day05](day05/) | GitHub REST tools and a hand-written tool-calling loop |
| 6 | [day06](day06/) | The loop moved into Microsoft Agent Framework, with guardrails |
| 7 | [day07](day07/), [notes/past-fixes](notes/past-fixes/) | Embeddings of past fixes, local index and search |
| 8 | [day08](day08/) | Past-fix search as the agent's third tool; confidence set in code |
| 9 | [triage.yml](.github/workflows/triage.yml) | The agent runs on its own when CI fails |
| 10 | [day10](day10/) | Azure Monitor alert classifier and its eval |
| 11 | [day11](day11/) | Alert digest posted as a GitHub issue |

The `fail/*` branches each break the build in one deliberate way (missing package, failing test, wrong secret name, an error no note covers), to show the agent at work.

## Run it

> **Status:** the Azure resources behind this repo were removed after the demo (Dec 2026), and the `triage` and `alert-digest` workflows are disabled. To run it, create your own Azure AI Foundry deployment ([infra/main.tf](infra/main.tf)) or point `.env` at Ollama, set the values below, and re-enable the workflows. CI still runs ruff and the offline tests; the 5 model tests skip without a key.

```bash
python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # macOS/Linux: cp; then fill in the MODEL_* values
python day07/build_index.py         # embed the past-fix notes (once)
python day08/agent.py "Why did the last run fail?"
python day11/digest.py              # needs only the MODEL_* values
```

In GitHub Actions the same values come from repo variables (`MODEL_ENDPOINT`, `MODEL_NAME`, `EMBED_MODEL_NAME`) and one secret (`MODEL_API_KEY`).
