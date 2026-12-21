
import time
from collections import defaultdict, deque
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

client = OpenAI()

class RateLimiter:
    def __init__(self, max_requests=3, window=60):
        self.max_requests = max_requests
        self.window = window
        self.requests = defaultdict(deque)

    def allow_request(self, user_id):
        now = time.time()
        user_requests = self.requests[user_id]

        # Remove expired requests
        while user_requests and now - user_requests[0] >= self.window:
            user_requests.popleft()

        if len(user_requests) >= self.max_requests:
            return False

        user_requests.append(now)
        return True


limiter = RateLimiter(max_requests=3, window=60)


def ask_agent(user_id, question):

    # Step 1: Check rate limit
    if not limiter.allow_request(user_id):
        return "Rate limit exceeded. Try again later."

    # Step 2: Invoke LLM
    print("Invoking LLM...")

    response = client.responses.create(
        model="gpt-6-luna",
        input=question
    )

    # Step 3: Return model response
    return response.output_text


# Simulate user requests
for i in range(5):
    answer = ask_agent(
        user_id="user123",
        question=f"Explain AI concept number {i+1}"
    )

    print(f"Request {i+1}: {answer}")
