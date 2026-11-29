import os
import warnings
import logging

# Suppress unnecessary warnings
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Suppress logging messages
logging.getLogger("opentelemetry").setLevel(logging.CRITICAL)
logging.getLogger("google").setLevel(logging.CRITICAL)

from guardrails import Guard
from guardrails.hub import ProfanityFree

guard = Guard().use(
    ProfanityFree(on_fail="exception")
)

try:
    text = input("Enter some text: ")

    result = guard.validate(text)

    print("\nValidation successful!")
    print("Output:", result.validated_output)

except Exception as e:
    print("\nValidation failed!")
    print("Reason:", e)