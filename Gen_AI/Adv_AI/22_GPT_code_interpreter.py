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
            "container": container.id
        }
    ],
    tool_choice="required",
    include=["code_interpreter_call.outputs"],
    input="Use Python to calculate 100 * 25"
)

for item in response.output:
    print(item.model_dump_json(indent=2))