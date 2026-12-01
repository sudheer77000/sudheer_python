from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase
import os
from dotenv import load_dotenv

# Load API key
load_dotenv()

# Get inputs from command prompt
context = input("Enter the context: ")
question = input("Enter the question: ")
answer = input("Enter the AI-generated answer: ")

# Create test case
test_case = LLMTestCase(
    input=question,
    actual_output=answer,
    retrieval_context=[context]
)

# Define faithfulness metric
metric = FaithfulnessMetric(
    threshold=0.7,
    model="gpt-4o-mini"
)

# Evaluate
metric.measure(test_case)

# Display results
print("\n========== Faithfulness Results ==========")
print("Question :", question)
print("Answer  :", answer)
print("Score   :", metric.score)
print("Reason  :", metric.reason)

if metric.score >= 0.7:
    print("Status  : PASS - Answer is sufficiently faithful")
else:
    print("Status  : FAIL - Answer may contain unsupported information")