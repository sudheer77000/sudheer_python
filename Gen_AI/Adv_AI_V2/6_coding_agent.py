
import os
import sys
import subprocess
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()
# ----------------------------------
# 1. Configuration
# ----------------------------------

MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
WORKSPACE = Path(__file__).parent / "workspace"
WORKSPACE.mkdir(exist_ok=True)

client = OpenAI()

# ----------------------------------
# 2. Ask GPT to generate code
# ----------------------------------

def ask_gpt(prompt):

    response = client.responses.create(
        model=MODEL,
        instructions="""
You are a helpful Python coding agent.

Rules:
- Generate clean Python code.
- Return executable Python code only.
- Do not use Markdown code fences.
- Include helpful comments.
- Do not intentionally create destructive code.
""",
        input=prompt
    )

    return response.output_text.strip()


# ----------------------------------
# 3. Clean generated code
# ----------------------------------

def clean_code(code):

    code = code.strip()

    if code.startswith("```"):
        lines = code.splitlines()

        if lines[-1].strip() == "```":
            lines = lines[:-1]

        lines = lines[1:]
        code = "\n".join(lines)

    return code


# ----------------------------------
# 4. Save Python file
# ----------------------------------

def save_code(code):

    file_path = WORKSPACE / "generated_program.py"

    file_path.write_text(code, encoding="utf-8")

    print("\nCode saved to:", file_path)

    return file_path


# ----------------------------------
# 5. Run generated Python code
# ----------------------------------

def run_code(file_path):

    try:
        result = subprocess.run(
            [sys.executable, str(file_path)],
            cwd=WORKSPACE,
            capture_output=True,
            text=True,
            timeout=10
        )

        print("\n--- Program Output ---")
        print(result.stdout)

        if result.returncode != 0:
            print("\n--- Program Error ---")
            print(result.stderr)

        return result.returncode, result.stderr

    except subprocess.TimeoutExpired:
        return -1, "Program exceeded the 10-second time limit."


# ----------------------------------
# 6. Main coding agent
# ----------------------------------

def coding_agent(task):

    print("\nAI is generating your code...")

    code = ask_gpt(task)
    code = clean_code(code)

    file_path = save_code(code)

    print("\n--- Generated Code ---")
    print(code)

    for attempt in range(3):

        approval = input(
            "\nReview the code. Run it? (y/n): "
        ).lower().strip()

        if approval != "y":
            print("Execution cancelled.")
            return

        return_code, error = run_code(file_path)

        if return_code == 0:
            print("\nSuccess! Your program ran successfully.")
            return

        print("\nThe program encountered an error.")

        if attempt == 2:
            print("Maximum repair attempts reached.")
            return

        print("\nAsking GPT to fix the error...")

        repair_prompt = f"""
The following Python program produced an error.

Original task:
{task}

Current code:
{code}

Error:
{return_code}
{error}

Fix the program.

Return the complete corrected Python code only.
"""

        code = clean_code(ask_gpt(repair_prompt))
        file_path = save_code(code)

        print("\n--- Corrected Code ---")
        print(code)


# ----------------------------------
# 7. Start the agent
# ----------------------------------

def main():

    print("==============================")
    print("    MY PYTHON CODING AGENT")
    print("==============================")

    while True:

        task = input(
            "\nWhat should I build? (or type exit): "
        ).strip()

        if task.lower() == "exit":
            print("Goodbye!")
            break

        if not task:
            continue

        try:
            coding_agent(task)

        except Exception as error:
            print("\nAgent error:", error)


if __name__ == "__main__":
    main()
