import os
os.environ["OTEL_SDK_DISABLED"] = "true"

from guardrails import Guard
from guardrails_ai.profanity_free import ProfanityFree

guard = Guard().use(ProfanityFree(on_fail="fix"))

text = input("Please comment : ")
result = guard.validate(text)

print("Original:", text)
print("Fixed:   ", result.validated_output)
print("Passed:  ", result.validation_passed)

for s in result.validation_summaries:
    print(s.validator_name, s.failure_reason, sep=" | ")