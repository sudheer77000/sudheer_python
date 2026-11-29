
"""
openai + python-dotenv: validate a live LLM response.
"""
import common
from guardrails import Guard
from movie_review import MovieReview

def main():
    movie_name = input("Enter the movie name: ")

    PROMPT = f"""
    Generate a structured JSON response for a movie review
    with the following keys:
    - title: name of the movie
    - sentiment: 'positive' or 'negative'
    - key_points: a list of 2-3 bullet points summarizing the movie

    Movie: {movie_name}

    IMPORTANT:
    - The title must be exactly "{movie_name}".
    - Do not change or replace the movie title.
    """

    client = common.get_openai_client()

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful assistant that always responds in valid JSON only.",
            },
            {"role": "user", "content": PROMPT},
        ],
        temperature=0.3,
    )

    generated = response.choices[0].message.content

    print("--- Raw LLM output ---")
    print(generated)

    print("\n--- Validation ---")
    guard = Guard.for_pydantic(output_class=MovieReview)
    common.print_outcome(guard.parse(generated))


if __name__ == "__main__":
    main()
