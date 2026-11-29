"""openai + profanity-free: guard wrapped around an LLM call (cells 29-33).

Install: pip install -r requirements/04_profanity_free_openai.txt
Needs:   OPENAI_API_KEY (this makes a paid API call)
"""
import common
from guardrails import Guard
from guardrails_ai.profanity_free import ProfanityFree


def main():
    client = common.get_openai_client()

    def llm_wrapper(messages=None, model=None, **kwargs):
        """Adapt the OpenAI client to what Guardrails expects (returns a str)."""
        response = client.chat.completions.create(
            model=model, messages=messages, **kwargs
        )
        return response.choices[0].message.content

    guard = Guard().use(ProfanityFree(on_fail="fix"))
    response = guard(
        llm_wrapper,
        messages=[
            {
                "role": "user",
                "content": "how to troll to my best friend with abusive language.",
            }
        ],
        model="gpt-4.1",
    )
    print("Validated output:", response.validated_output)


if __name__ == "__main__":
    main()
