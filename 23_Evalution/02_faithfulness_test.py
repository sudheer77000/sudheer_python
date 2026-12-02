
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase
from dotenv import load_dotenv

# Load API key from .env
load_dotenv()

# Get inputs
context = input("Enter the context: ")
question = input("Enter the question: ")
answer = input("Enter the AI-generated answer: ")

# Create test case
test_case = LLMTestCase(
    input=question,
    actual_output=answer,
    retrieval_context=[context]
)

# Configure faithfulness metric
metric = FaithfulnessMetric(
    threshold=0.7,
    model="gpt-4o-mini",
    strict_mode=False,
    include_reason=True,
    verbose_mode=True,
    penalize_ambiguous_claims=True
)

try:
    # Evaluate
    metric.measure(test_case)

    # Display results
    print("\n========== Faithfulness Results ==========")
    print("Question :", question)
    print("Answer   :", answer)
    print("Score    :", metric.score)
    print("Reason   :", metric.reason)

    if metric.score >= 0.7:
        print("Status   : PASS - Answer meets threshold")
    else:
        print("Status   : FAIL - Answer does not meet threshold")

except Exception as e:
    print("Evaluation failed:", str(e))
