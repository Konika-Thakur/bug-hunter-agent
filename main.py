import sys

from config import GROQ_API_KEY, FINAL_REPORT, REPRO_SCRIPT, TRACE_LOG
from orchestrator import run
from dotenv import load_dotenv
load_dotenv()


def main():
    if not GROQ_API_KEY:
        print("Error: GROQ_API_KEY environment variable is not set.")
        sys.exit(1)

    print("Bug Hunter - Multi-Agent System")
    print("-" * 40)

    report = run()

    print()
    print("=" * 40)
    print("PIPELINE COMPLETE")
    print("=" * 40)
    print(f"Final Report  : {FINAL_REPORT}")
    print(f"Repro Script  : {REPRO_SCRIPT}")
    print(f"Agent Trace   : {TRACE_LOG}")
    print()
    print(f"Severity      : {report['bug_summary']['severity']}")
    print(f"Root Cause    : {report['root_cause']['hypothesis'][:120]}")
    print(f"Confidence    : {report['root_cause']['confidence']}")
    print(f"Reproduced    : {report['repro']['reproduced']}")
    print(f"Repro Attempts: {report['repro']['attempts']}")
    print(f"Verdict       : {report['review']['verdict']}")


if __name__ == "__main__":
    main()
