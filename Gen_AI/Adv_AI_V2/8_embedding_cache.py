
import chromadb
from openai import OpenAI
import hashlib
from dotenv import load_dotenv
load_dotenv()

# Initialize OpenAI
openai_client = OpenAI()

# Initialize ChromaDB
chroma_client = chromadb.PersistentClient(
    path="./embedding_cache_db"
)

collection = chroma_client.get_or_create_collection(
    name="embedding_cache"
)


def get_cache_id(text):
    # Generate unique ID for exact text
    return hashlib.sha256(text.encode()).hexdigest()


def get_embedding(text):

    cache_id = get_cache_id(text)

    # Check whether embedding already exists
    result = collection.get(
        ids=[cache_id],
        include=["embeddings"]
    )

    if result["ids"]:
        print("\nCACHE HIT")
        print("Retrieving stored embedding...")

        return result["embeddings"][0]

    print("\nCACHE MISS")
    print("Generating embedding...")

    # Generate embedding using OpenAI
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )

    embedding = response.data[0].embedding

    # Store embedding in ChromaDB
    collection.add(
        ids=[cache_id],
        embeddings=[embedding],
        documents=[text]
    )

    print("Embedding stored in ChromaDB.")
    print("Embedding dimensions:", len(embedding))

    return embedding


# Command-line interface
print("=" * 40)
print("       EMBEDDING CACHE SYSTEM")
print("=" * 40)

while True:

    question = input("\nEnter question: ")

    if question.lower() == "exit":
        print("Goodbye!")
        break

    if not question.strip():
        continue

    embedding = get_embedding(question)

    print("Embedding vector retrieved/generated successfully.")
