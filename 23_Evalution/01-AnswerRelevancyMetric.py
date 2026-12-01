
import os
from dotenv import load_dotenv

from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from deepeval.metrics import AnswerRelevancyMetric

# Load API key
load_dotenv()

question = input("Enter your question: ")
answer = input("Enter the AI-generated answer: ")

# Define test data
test_case = LLMTestCase(
    input=question,
    actual_output=answer
)

# Define evaluation metric
answer_relevancy = AnswerRelevancyMetric(
    threshold=0.7,
    model="gpt-4o-mini"
)

# Run evaluation
answer_relevancy.measure(test_case)

print("Answer Relevancy Score:", answer_relevancy.score)
print("Reason:", answer_relevancy.reason)

# Check whether the test passes
assert_test(test_case, [answer_relevancy])
