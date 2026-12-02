
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def hallucination_metric(question, answer, reference):

    texts = [reference, answer]

    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform(texts)

    similarity = cosine_similarity(
        vectors[0], vectors[1]
    )[0][0]

    hallucination_score = 1 - similarity

    print("\n--- Hallucination Evaluation ---")
    print("Question:", question)
    print("Answer:", answer)
    print("Reference:", reference)

    print("\nSimilarity Score:", round(similarity, 2))
    print("Hallucination Score:", round(hallucination_score, 2))

    if hallucination_score < 0.3:
        print("Result: Low potential hallucination")
    else:
        print("Result: Possible hallucination")


# Get input from terminal
question = input("Enter your question: ")
answer = input("Enter AI-generated answer: ")
reference = input("Enter correct reference answer: ")

hallucination_metric(question, answer, reference)
