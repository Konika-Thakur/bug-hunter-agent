import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Model + LLM config
GROQ_MODEL = "llama-3.1-8b-instant"
MAX_TOKENS = 2048
MAX_REPRO_RETRIES = 3

# Input files
INPUTS = {
    "bug_report": "inputs/bug_report.md",
    "log_file": "inputs/app.log",
    "source_file": "inputs/payment_processor.py",
}

# Output files
OUTPUT_DIR = "outputs"
REPRO_SCRIPT = "outputs/repro_test.py"
FINAL_REPORT = "outputs/final_report.json"
TRACE_LOG = "outputs/agent_trace.log"

# API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")