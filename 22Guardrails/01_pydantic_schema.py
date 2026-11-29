"""guardrails-ai + pydantic: validate JSON against a schema (cells 5-14).

Install: pip install -r requirements/01_pydantic_schema.txt
"""
import common
from guardrails import Guard

from movie_review import MovieReview

VALID = """
{
  "title": "Inception",
  "sentiment": "positive",
  "key_points": ["Mind-bending plot", "Brilliant direction"]
}
"""

MISSING_SENTIMENT = """
{
  "title": "Inception",
  "key_points": ["Mind-bending plot", "Brilliant direction"]
}
"""


def main():
    guard = Guard.for_pydantic(output_class=MovieReview)

    print("--- Valid JSON ---")
    common.print_outcome(guard.parse(VALID))

    print("\n--- JSON missing 'sentiment' ---")
    common.print_outcome(guard.parse(MISSING_SENTIMENT))


if __name__ == "__main__":
    main()
