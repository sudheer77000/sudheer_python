
from openai import OpenAI
from dotenv import load_dotenv
import os
import base64
load_dotenv()
client = OpenAI()

response = client.responses.create(
    model="gpt-6-luna",
    input=""Generate a futuristic city in Sydney, Australia",
    tools=[
        {
            "type": "image_generation",
            "model": "gpt-image-2.5-sunburst"
             "quality": "low"
        }
    ]
)

for output in response.output:
    if output.type == "image_generation_call":
        image = base64.b64decode(output.result)

        with open("generated.png", "wb") as f:
            f.write(image)

        print("Image generated!")