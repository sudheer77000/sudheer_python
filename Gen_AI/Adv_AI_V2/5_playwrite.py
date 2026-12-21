
import os
import json

from dotenv import load_dotenv
from openai import OpenAI
from playwright.sync_api import sync_playwright


# -----------------------------------------
# 1. Load API key
# -----------------------------------------

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file")

client = OpenAI(api_key=api_key)

MODEL = "gpt-6-luna"


# -----------------------------------------
# 2. Get plain English input
# -----------------------------------------

def get_user_description():

    print("\n====================================")
    print("       AI FORM FILLING AGENT")
    print("====================================")

    print("\nDescribe what you want to enter in the form.")
    print("You can write naturally in plain English.")

    print("\nExample:")
    print(
        "My name is David Miller. "
        "My email is david@gmail.com. "
        "My phone number is 9876543210. "
        "I live in Abu Dhabi."
    )

    print("\nType your description below.")
    print("Press ENTER when finished (single line input).")

    description = input("\nYour description: ").strip()

    if not description:
        raise ValueError("Please enter some information.")

    return description


# -----------------------------------------
# 3. Extract form fields from webpage
# -----------------------------------------

def extract_form_fields(page):

    fields_locator = page.locator(
        "form input, form textarea, form select"
    )

    fields = fields_locator.evaluate_all("""
        elements => elements.map((el, index) => {

            const tag = el.tagName.toLowerCase();

            const type =
                tag === "select" ? "select-one" :
                tag === "textarea" ? "textarea" :
                (el.getAttribute("type") || "text").toLowerCase();

            if (el.disabled || el.type === "hidden") {
                return null;
            }

            if (!["text", "email", "tel", "number",
                  "url", "search", "textarea",
                  "select-one"].includes(type)) {
                return null;
            }

            const labelElement = el.labels?.[0];

            const label =
                labelElement?.innerText?.trim() ||
                el.getAttribute("aria-label") ||
                el.getAttribute("placeholder") ||
                el.name ||
                el.id ||
                "";

            if (!label) {
                return null;
            }

            const options = tag === "select"
                ? Array.from(el.options)
                    .filter(option => option.value)
                    .map(option => ({
                        label: option.text.trim(),
                        value: option.value
                    }))
                : [];

            return {
                index: index,
                tag: tag,
                type: type,
                label: label,
                required: el.required,
                options: options
            };

        }).filter(Boolean)
    """)

    return fields


# -----------------------------------------
# 4. AI maps English description to fields
# -----------------------------------------

def map_description_to_fields(fields, description):

    compact_input = {
        "fields": fields,
        "user_description": description
    }

    instructions = """
    You are an intelligent web form filling assistant.

    Understand the user's plain English description.

    Extract the information provided by the user
    and map it to the matching webpage form fields.

    Rules:

    1. Understand natural English.
    2. Use only information explicitly provided.
    3. Never invent missing information.
    4. Ignore fields without matching information.
    5. For dropdowns, select only an available option.
    6. Use the exact dropdown option value.
    7. Return only valid mappings.
    8. Do not submit the form.
    """

    schema = {
        "type": "object",
        "properties": {
            "mappings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "index": {"type": "integer"},
                        "value": {"type": "string"}
                    },
                    "required": ["index", "value"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["mappings"],
        "additionalProperties": False
    }

    print("\nSending description to AI...")

    response = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=json.dumps(
            compact_input,
            separators=(",", ":")
        ),
        text={
            "format": {
                "type": "json_schema",
                "name": "form_mapping",
                "strict": True,
                "schema": schema
            }
        },
        max_output_tokens=500
    )

    print("\nAI mapping completed.")

    if response.usage:
        print("Input tokens:", response.usage.input_tokens)
        print("Output tokens:", response.usage.output_tokens)

    result = json.loads(response.output_text)

    return result["mappings"]


# -----------------------------------------
# 5. Fill webpage fields
# -----------------------------------------

def fill_form(page, fields, mappings):

    locator = page.locator(
        "form input, form textarea, form select"
    )

    filled_count = 0

    print("\nFilling form fields...")

    for mapping in mappings:

        index = mapping["index"]
        value = mapping["value"]

        # Validate index
        if index < 0 or index >= len(fields):
            continue

        field = fields[index]

        field_type = field["type"]
        field_label = field["label"]

        field_locator = locator.nth(index)

        # Validate dropdown values
        if field_type == "select-one":

            allowed_values = [
                option["value"]
                for option in field["options"]
            ]

            if value not in allowed_values:
                print(
                    f"Skipped {field_label}: "
                    "invalid dropdown value"
                )
                continue

            field_locator.select_option(value=value)

        else:

            field_locator.fill(value)

        filled_count += 1

        print(f"Filled: {field_label} = {value}")

    print(f"\nTotal fields filled: {filled_count}")


# -----------------------------------------
# 6. Main execution
# -----------------------------------------

def main():

    description = get_user_description()

    # Practice website
    website_url = (
        "https://demoqa.com/automation-practice-form"
    )

    with sync_playwright() as p:

        browser = p.chromium.launch(
            channel="chrome",
            headless=False
        )

        page = browser.new_page()

        try:

            print("\nOpening website...")

            page.goto(
                website_url,
                wait_until="domcontentloaded"
            )

            page.locator("form").wait_for(
                state="visible",
                timeout=15000
            )

            print("Website opened successfully.")

            # Extract webpage fields
            fields = extract_form_fields(page)

            if not fields:
                print("No supported form fields found.")
                return

            print(
                f"\nDetected {len(fields)} form fields."
            )

            # AI interpretation
            mappings = map_description_to_fields(
                fields,
                description
            )

            # Fill form
            fill_form(
                page,
                fields,
                mappings
            )

            print("\n====================================")
            print("FORM FILLING COMPLETED")
            print("====================================")

            print(
                "\nPlease review the filled fields "
                "in the browser."
            )

            print(
                "The form will NOT be submitted automatically."
            )

            input(
                "\nPress ENTER to close the browser..."
            )

        finally:

            browser.close()


if __name__ == "__main__":
    main()
