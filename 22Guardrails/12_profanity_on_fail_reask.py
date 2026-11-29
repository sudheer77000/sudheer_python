
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

import litellm
from guardrails import Guard
from guardrails_ai.profanity_free import ProfanityFree

# Get API key from environment
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file")

# Create guard
guard = Guard().use(ProfanityFree(on_fail="reask"))

prompt = input("Enter your prompt: ")

try:
    result = guard(
        litellm.completion,
        model="gpt-4o-mini",
        api_key=api_key,
        messages=[
            {"role": "user", "content": prompt}
        ],
        num_reasks=2,
    )

    print("\nResponse:")
    print(result.validated_output)

    print("\nValidation:")
    print(result.validation_passed)

except Exception as e:
    print("Error:", e)
