
import os
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

# Persistent ChromaDB storage
chroma_client = chromadb.PersistentClient(
    path="./semantic_cache_db"
)

collection = chroma_client.get_or_create_collection(
    name="llm_answer_cache",
    metadata={"hnsw:space": "cosine"}
)


def create_embedding(text):
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding


def ask_llm(question):
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "Answer the user's question clearly and accurately."
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )

    return response.choices[0].message.content


def get_answer(question):

    # Step 1: Convert question into embedding
    question_embedding = create_embedding(question)

    # Step 2: Search ChromaDB
    if collection.count() > 0:

        results = collection.query(
            query_embeddings=[question_embedding],
            n_results=1,
            include=["metadatas", "distances"]
        )

        if results["ids"][0]:

            distance = results["distances"][0][0]

            # Lower cosine distance means more similar
            if distance < 0.15:

                print("\nSEMANTIC CACHE HIT")
                print("Retrieved answer from cache")

                return results["metadatas"][0][0]["answer"]

    # Step 3: Cache miss - call GPT
    print("\nCACHE MISS - Calling GPT model")

    answer = ask_llm(question)

    # Step 4: Save question and answer
    collection.add(
        ids=[f"question_{collection.count()}"],
        embeddings=[question_embedding],
        documents=[question],
        metadatas=[{"answer": answer}]
    )

    print("Answer saved in ChromaDB")

    return answer


# Command prompt application
print("AI Chatbot with Semantic Cache")
print("Type 'exit' to stop")

while True:

    question = input("\nYou: ")

    if question.lower() == "exit":
        break

    answer = get_answer(question)

    print("\nAI:", answer)
