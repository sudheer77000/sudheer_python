"""Shared setup. Import this BEFORE guardrails / torch in every program."""
import ctypes
import logging
import os
import sys
import warnings

# Guard() reloads ~/.guardrailsrc each time it is created, so setting
# `settings.rc.enable_metrics = False` (as the notebook did) gets overwritten.
# This env var must be set before guardrails is imported and turns off export.
os.environ["OTEL_SDK_DISABLED"] = "true"

# Windows fix for WinError 1114 (c10.dll): load the system Visual C++ runtime
# before torch, so older copies on PATH (Anaconda, AWS CLI) are not picked up.
if sys.platform == "win32":
    for _dll in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"):
        _path = os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"), "System32", _dll
        )
        try:
            ctypes.WinDLL(_path)
        except OSError as e:
            print(f"Warning: could not preload {_dll}: {e}")

try:
    import torch  # noqa: F401  (must load before guardrails when installed)
except ImportError:
    pass  # programs 01-04 and 07 do not need torch

# LLM text can contain characters the Windows console code page cannot print.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

warnings.filterwarnings("ignore", category=UserWarning, module="guardrails")
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=PendingDeprecationWarning)
logging.getLogger("presidio-analyzer").setLevel(logging.ERROR)


def ensure_nltk_punkt():
    """Download the NLTK sentence tokenizer if missing (notebook cell 48 error)."""
    import nltk

    try:
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        nltk.download("punkt_tab")


def get_openai_client():
    """Create an OpenAI client from OPENAI_API_KEY (environment or .env)."""
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()  # looks in this folder, then its parent folders
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        sys.exit("OPENAI_API_KEY not found. Add it to a .env file in this folder.")
    return OpenAI(api_key=api_key)


def print_outcome(outcome):
    """Print a ValidationOutcome, including the reason when it failed."""
    if outcome.validation_passed:
        print("Validation Passed!")
        print(outcome.validated_output)
        return
    print("Validation Failed!")
    if outcome.reask and outcome.reask.fail_results:
        print("Reason:", outcome.reask.fail_results[0].error_message)
    else:
        print("Reason:", outcome.validation_summaries or outcome.error)
