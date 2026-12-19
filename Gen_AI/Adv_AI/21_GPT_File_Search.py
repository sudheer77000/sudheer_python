from openai import OpenAI
from dotenv import load_dotenv
import os
load_dotenv()

client = OpenAI()

from openai import OpenAI

client = OpenAI()

# METHOD 1: Connect existing uploaded file
def connect_existing_file(file_id):

    # Create searchable storage
    store = client.vector_stores.create(
        name="My Uploaded Documents"
    )

    # Attach existing file
    result = client.vector_stores.files.create_and_poll(
        vector_store_id=store.id,
        file_id=file_id
    )

    if result.status != "completed":
        raise Exception("File indexing failed: " + result.status)

    print("File connected successfully!")
    print("Vector Store ID:", store.id)

    return store.id


# METHOD 2: Ask questions using file_search
def ask_question(vector_store_id, question):

    response = client.responses.create(
        model="gpt-6-luna",
        input=question,
        tools=[
            {
                "type": "file_search",
                "vector_store_ids": [vector_store_id]
            }
        ]
    )

    return response.output_text


# MAIN PROGRAM

# Find your existing uploaded file
files = client.files.list()

for f in files.data:
    print(f.filename, f.id)

# Enter your existing File ID
file_id = input("Enter File ID: ")

# Connect existing file
vector_store_id = connect_existing_file(file_id)

# Ask questions
questions = [
    "What is this document about?",
    "What is the company name?",
    "What are the main points?",
    "Summarize this document."
]

for question in questions:

    print("\nQuestion:", question)

    answer = ask_question(vector_store_id, question)

    print("Answer:", answer)
