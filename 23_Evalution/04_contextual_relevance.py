
from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import ContextualRelevancyMetric
from dotenv import load_dotenv

# Load API key from .env
load_dotenv()

# User question
input_question = "What is the capital of France?"

# Retrieved context
retrieval_context = [
    "Paris is the capital of France.",
    "France is located in Western Europe.",
    "Germany's capital city is Berlin."
]

# Expected / actual answer
actual_output = "The capital of France is Paris."

# Create test case
test_case = LLMTestCase(
    input=input_question,
    actual_output=actual_output,
    retrieval_context=retrieval_context
)

# Define metric
metric = ContextualRelevancyMetric(
    threshold=0.7,
    model="gpt-4o-mini",
    include_reason=True
)

# Evaluate
metric.measure(test_case)

print("Contextual Relevancy Score:", metric.score)
print("Reason:", metric.reason)
