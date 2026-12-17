# Bug Hunter

Give it a bug report, a log and the source file. Seven agents work through them in turn and return the likely cause, a script that reproduces the bug and a reviewed fix.

Built with LangGraph and Llama 3.1 on Groq.

## Pipeline

```mermaid
flowchart LR
    t[Triage] --> l[Read logs] --> c[Map the code] --> h[Rank causes] --> r[Reproduce] --> f[Plan the fix] --> k[Criticise]
```

| Agent | Role |
|---|---|
| TriageAgent | Parses bug report into structured data |
| LogAnalystAgent | Extracts stack traces, errors, and key evidence from logs |
| ContextBuilder | Maps source code structure to the failure path |
| HypothesisRanker | Ranks candidate hypotheses by evidence strength |
| ReproductionAgent | Generates and iteratively refines a self-contained repro script |
| FixPlannerAgent | Produces root cause analysis and a concrete patch with code |
| CriticAgent | Reviews the fix plan and flags risks or missing edge cases |

## Setup

```bash
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key" > .env
```

## Inputs

Place these files in `inputs/`:

- `bug_report.md` — written bug description
- `app.log` — application log file
- `payment_processor.py` — source file under investigation

## Run

```bash
python main.py
```

## Outputs

| File | Description |
|---|---|
| `outputs/final_report.json` | Full structured report |
| `outputs/repro_test.py` | Generated reproduction script |
| `outputs/agent_trace.log` | Step-by-step agent execution log |

## Project Structure

```
.
├── main.py
├── orchestrator.py
├── graph.py
├── state.py
├── config.py
├── llm_client.py
├── tools.py
├── tracer.py
├── requirements.txt
├── agents/
│   ├── triage_agent.py
│   ├── log_analyst_agent.py
│   ├── context_builder.py
│   ├── hypothesis_ranker.py
│   ├── reproduction_agent.py
│   ├── fix_planner_agent.py
│   └── critic_agent.py
├── inputs/
│   ├── bug_report.md
│   ├── app.log
│   └── payment_processor.py
└── outputs/
```
