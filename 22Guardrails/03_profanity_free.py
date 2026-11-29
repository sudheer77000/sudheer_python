"""guardrails-ai-profanity-free: detect profanity (cells 26-28, 34-41).

Install: pip install -r requirements/03_profanity_free.txt
"""
import common  # noqa: F401
from guardrails import Guard
from guardrails.validator_base import FailResult
from guardrails_ai.profanity_free import ProfanityFree


def handle_profanity(output: str, fail_result: FailResult) -> str:
    """Custom handler: replace known bad words (or raise here to stop)."""
    print("Profanity detected:", fail_result.error_message)
    return output.replace("stupid", "kind").replace("idiot", "person")


def main():
    guard = Guard().use(ProfanityFree(on_fail="exception"))
    for text in ("You are a beautiful person!", "You are a stupid idiot!"):
        print(f"\n--- on_fail=exception: {text}")
        try:
            print("Passed:", guard.validate(text).validation_passed)
        except Exception as e:
            print("Blocked:", e)

    print("\n--- on_fail=custom handler ---")
    guard = Guard().use(ProfanityFree(on_fail=handle_profanity))
    res = guard.validate("You are a stupid idiot!")
    print("Original Output:", res.raw_llm_output)
    print("Final Clean Output:", res.validated_output)
    for v in res.validation_summaries:
        print(f"Validator: {v.validator_name}")
        print(f"Status: {v.validator_status}")
        print(f"Reason: {v.failure_reason}")


if __name__ == "__main__":
    main()
