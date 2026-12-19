
from openai import OpenAI
from dotenv import load_dotenv
import os
load_dotenv()

client = OpenAI()

response = client.responses.create(
    model="gpt-6-luna",
    tools=[
        {
            "type": "code_interpreter",
            "container": {"type": "auto"}
        }
    ],
    tool_choice="required",
    include=["code_interpreter_call.outputs"],
    input="""
    Use Python to:
    1. Create a list of numbers from 1 to 10.
    2. Calculate their sum.
    3. Calculate their average.
    4. Print all results.
    """
)

# Display final AI answer
print("\n========== AI ANSWER ==========")
print(response.output_text)

# Display generated Python code and execution results
print("\n========== EXECUTION DETAILS ==========")

for item in response.output:

    if item.type == "code_interpreter_call":

        print("\nCONTAINER ID:", item.container_id)
        print("\nGENERATED PYTHON CODE:")
        print(item.code)

        print("\nEXECUTION OUTPUT:")

        if item.outputs:
            for output in item.outputs:
                if output.type == "logs":
                    print(output.logs)
                elif output.type == "image":
                    print("Generated image:", output.url)
