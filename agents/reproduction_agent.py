import json
import os

from config import MAX_REPRO_RETRIES, REPRO_SCRIPT
from llm_client import call_llm
from tools import read_file, run_script, write_file
from tracer import log, log_tool

# SYSTEM = """You are a test engineer. Given a bug hypothesis, log evidence, and source code, write a minimal Python script that triggers the reported failure.
# Rules:
# - The script must be completely self-contained with no external imports beyond stdlib
# - Inline only the minimal code needed to reproduce the failure path inferred from logs and source
# - Print FAIL: <reason> if the bug is triggered, PASS if not
# - Exit with code 1 on FAIL, 0 on PASS
# Return only the raw Python code with no markdown fences."""

SYSTEM = """You are a test engineer.
Your task is to write a minimal, self-contained Python script that reproduces a failure based on a given hypothesis, logs, and source code.

STRICT RULES:
* Return only raw Python code (no markdown, no backticks, no explanation)
* The script must be fully self-contained (no external imports beyond Python standard library)
* Include only the minimal code required to reproduce the failure
* Do not include unused functions or extra logic
* The script must deterministically reproduce the failure (no randomness)
* Always print exactly one of:
  * "FAIL: <reason>" if the failure is triggered
  * "PASS" if not triggered
* Exit with:
  * exit(1) on FAIL
  * exit(0) on PASS

REPRODUCTION STRATEGY:
* Reconstruct only the relevant portion of the source code
* Inject the minimal input that triggers the failure
* If the bug involves None/null, explicitly simulate it
* If logs show a specific exception, reproduce that exact scenario

EXAMPLE:

Input:
Hypothesis: Function crashes when payment_method is None
Logs: AttributeError: 'NoneType' object has no attribute 'charge'
Source:
def charge(method):
    return method.charge()

def process():
    method = None
    return charge(method)

Output:
import sys

def charge(method):
    return method.charge()

def process():
    method = None
    return charge(method)

try:
    process()
    print("PASS")
    sys.exit(0)
except Exception as e:
    print("FAIL: " + str(e))
    sys.exit(1)
"""

# REFINE_SYSTEM = """You are a test engineer debugging a reproduction script that did not trigger the expected failure.
# Given the previous script, its output, and the original evidence, produce a revised script.
# Rules:
# - Correct the reproduction path based on the actual output
# - Keep the script self-contained and minimal
# - Print FAIL: <reason> on failure, PASS on success
# - Exit with code 1 on FAIL, 0 on PASS
# Return only the raw Python code with no markdown fences."""

REFINE_SYSTEM = """You are a test engineer refining a reproduction script.
The previous script did NOT trigger the expected failure.
Your task is to fix the script so that it correctly reproduces the failure.

STRICT RULES:
* Return only raw Python code (no markdown, no backticks, no explanation)
* Keep the script minimal and self-contained
* Modify only what is necessary to trigger the failure
* Do NOT add unnecessary complexity
* Use the error output to guide corrections
* Ensure deterministic behavior

OUTPUT REQUIREMENTS:
* Print "FAIL: <reason>" if failure is triggered
* Print "PASS" otherwise
* Exit with code 1 on FAIL, 0 on PASS

REFINEMENT STRATEGY:
* If PASS occurred → failure condition was not triggered → adjust inputs
* If wrong error occurred → align script with expected error from logs
* If no error → introduce missing failure condition (e.g., None, invalid input)
* Prefer small targeted fixes over rewriting the script

EXAMPLE:

Previous Script Output:
PASS

Expected Error:
AttributeError: NoneType has no attribute 'charge'

Fix:
Ensure the method being passed is None so the AttributeError is triggered.
"""


def _strip_fences(text: str) -> str:
    if not text.startswith("```"):
        return text
    lines = text.splitlines()
    end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
    return "\n".join(lines[1:end])


def _is_reproduced(result: dict) -> bool:
    return (
        result["returncode"] != 0
        or "AttributeError" in result["stderr"]
        or "FAIL" in result["stdout"]
    )


def run(state: dict) -> dict:
    log("ReproductionAgent", "Generating reproduction script from inferred evidence")
    source = read_file(state["source_path"])

    prompt = f"""Active Hypothesis:
{json.dumps(state.get("active_hypothesis", {}), indent=2)}

Log Analysis:
{json.dumps(state.get("log_analysis", {}), indent=2)}

Code Context:
{json.dumps(state.get("code_context", {}), indent=2)}

Source Code:
{source}

Write a minimal script that reproduces the failure path inferred from the evidence above."""

    script = _strip_fences(call_llm(SYSTEM, prompt))
    log_tool("ReproductionAgent", "call_llm", "repro_prompt", "initial script generated")

    os.makedirs(os.path.dirname(REPRO_SCRIPT), exist_ok=True)
    write_file(REPRO_SCRIPT, script)
    log_tool("ReproductionAgent", "write_file", REPRO_SCRIPT, "written")

    result = run_script(REPRO_SCRIPT)
    log_tool("ReproductionAgent", "run_script", REPRO_SCRIPT, f"rc={result['returncode']} stderr={result['stderr'][:80]}")

    attempts = 1
    reproduced = _is_reproduced(result)

    while not reproduced and attempts < MAX_REPRO_RETRIES:
        log("ReproductionAgent", f"Repro did not trigger failure, refining (attempt {attempts + 1})")

        refine_prompt = f"""Previous Script:
{script}

Stdout:
{result["stdout"]}

Stderr:
{result["stderr"]}

Active Hypothesis:
{json.dumps(state.get("active_hypothesis", {}), indent=2)}

Log Evidence:
{json.dumps(state["log_analysis"].get("key_evidence", []), indent=2)}

Revise the script to correctly trigger the failure."""

        script = _strip_fences(call_llm(REFINE_SYSTEM, refine_prompt))
        log_tool("ReproductionAgent", "call_llm", "refine_prompt", "refined script generated")

        write_file(REPRO_SCRIPT, script)
        result = run_script(REPRO_SCRIPT)
        log_tool("ReproductionAgent", "run_script", REPRO_SCRIPT, f"rc={result['returncode']} stderr={result['stderr'][:80]}")

        reproduced = _is_reproduced(result)
        attempts += 1

    not_reproducible = not reproduced

    if not_reproducible:
        log("ReproductionAgent", f"All {MAX_REPRO_RETRIES} attempts exhausted without triggering failure")
    else:
        log("ReproductionAgent", f"Reproduced after {attempts} attempt(s)")

    hypotheses = state.get("hypotheses", [])
    active = state.get("active_hypothesis", {})
    remaining = [h for h in hypotheses if h.get("id") != active.get("id")]

    if not_reproducible and remaining:
        next_hypothesis = remaining[0]
        log("ReproductionAgent", f"Switching to next hypothesis id={next_hypothesis.get('id')}")
    else:
        next_hypothesis = active

    return {
        **state,
        "active_hypothesis": next_hypothesis,
        "repro": {
            "script_path": REPRO_SCRIPT,
            "run_command": f"python {REPRO_SCRIPT}",
            "returncode": result["returncode"],
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "reproduced": reproduced,
            "not_reproducible": not_reproducible,
            "attempts": attempts,
        },
        "repro_attempts": attempts,
    }
