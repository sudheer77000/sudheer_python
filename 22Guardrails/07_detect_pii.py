"""guardrails-ai-detect-pii (Presidio + spaCy): find/redact PII (cells 53-77).

Install: pip install -r requirements/07_detect_pii.txt
         python -m spacy download en_core_web_lg
"""
import common
from guardrails import Guard
from guardrails.validator_base import FailResult
from guardrails_ai.detect_pii import DetectPII

ENTITIES = ["EMAIL_ADDRESS", "PHONE_NUMBER"]


def mask_phone(output: str, fail_result: FailResult) -> str:
    print("Detected violation:", fail_result.error_message)
    return output.replace("8770203200", "******")


def mask_email_domain(output: str, fail_result: FailResult) -> str:
    print("Detected PII:", fail_result.error_message)
    return output.replace("gmail.com", "[redacted-email]")


def main():
    common.ensure_nltk_punkt()

    print("--- on_fail=noop (report only) ---")
    guard = Guard().use(DetectPII(pii_entities=ENTITIES, on_fail="noop"))
    for text in (
        "Please send these details to my email address",
        "Please send these details to my email address something@yahoo.com",
    ):
        result = guard.validate(text)
        print(result.validated_output)
        if result.validation_passed:
            print("Prompt doesn't contain any PII")
        else:
            print("Prompt contains PII Data")

    print("\n--- on_fail=fix (redact) ---")
    guard = Guard().use(DetectPII(pii_entities=ENTITIES, on_fail="fix"))
    for text in ("Contact me at something@yahoo.com", "Contact me at maha@gmail.com"):
        print(guard.validate(text).validated_output)

    print("\n--- custom handler: phone (default entity set) ---")
    guard = Guard().use(DetectPII(on_fail=mask_phone))
    # Notebook input: 8 digits, not recognised as a phone number, passes unchanged.
    print(guard.validate("Contact me at '87702032'").validated_output)

    print("\n--- custom handler: email ---")
    guard = Guard().use(
        DetectPII(pii_entities=["EMAIL_ADDRESS"], on_fail=mask_email_domain)
    )
    result = guard.validate("Contact me at maha@gmail.com")
    print("Cleaned Output:", result.validated_output)


if __name__ == "__main__":
    main()
