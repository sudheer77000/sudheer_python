
import os
import json

from dotenv import load_dotenv
from openai import OpenAI
from playwright.sync_api import sync_playwright

# ==========================================
# 1. LOAD OPENAI CONFIGURATION
# ==========================================

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")


# ==========================================
# 2. CUSTOMER INFORMATION
# ==========================================

customer_data = {
    "first_name": "John",
    "last_name": "Smith",
    "email": "john@example.com",
    "mobile": "9876543210",
    "address": "Dubai, UAE"
}


# ==========================================
# 3. EXTRACT FORM FIELDS USING PLAYWRIGHT
# ==========================================

def extract_form_fields(page):

    locator = page.locator(
        "form input, form textarea, form select"
    )

    fields = locator.evaluate_all("""
        elements => elements.map((el, index) => {

            const tag = el.tagName.toLowerCase();

            const type = (
                el.getAttribute("type") || tag
            ).toLowerCase();

            const supportedTypes = [
                "text", "email", "tel",
                "number", "url", "search",
                "textarea", "select-one"
            ];

            const visible =
                el.getClientRects().length > 0 &&
                getComputedStyle(el).visibility !== "hidden";

            if (!visible ||
                !supportedTypes.includes(type)) {
                return null;
            }

            const labels = Array.from(
                el.labels || []
            ).map(label => label.innerText.trim());

            const label = labels.join(" ") ||
                el.getAttribute("aria-label") ||
                el.getAttribute("placeholder") ||
                el.getAttribute("name") ||
                el.id;

            const field = {
                index: index,
                label: label,
                tag: tag,
                type: type,
                required: el.required
            };

            if (tag === "select") {
                field.options = Array.from(
                    el.options
                ).filter(o => !o.disabled).map(o => ({
                    text: o.text.trim(),
                    value: o.value
                }));
            }

            return field;

        }).filter(Boolean);
    """)

    return fields


# ==========================================
# 4. ASK AI TO MAP CUSTOMER DATA TO FIELDS
# ==========================================

def get_ai_mapping(fields, customer_data):

    compact_input = {
        "fields": fields,
        "customer": customer_data
    }

    response = client.responses.create(

        model=MODEL,

        instructions="""
        Map customer data to website form fields.

        Rules:
        1. Match fields using their labels and types.
        2. Use only the supplied customer information.
        3. Do not invent missing information.
        4. Do not fill unrelated fields.
        5. For dropdowns, use an exact available option value.
        6. Return only valid field indexes and values.
        """,

        input=json.dumps(
            compact_input,
            separators=(",", ":")
        ),

        text={
            "format": {
                "type": "json_schema",
                "name": "form_mapping",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "mappings": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "index": {
                                        "type": "integer"
                                    },
                                    "value": {
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "index",
                                    "value"
                                ],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": ["mappings"],
                    "additionalProperties": False
                }
            }
        },

        max_output_tokens=400
    )

    print("\nAI TOKEN USAGE")
    print("Input tokens:", response.usage.input_tokens)
    print("Output tokens:", response.usage.output_tokens)

    return json.loads(response.output_text)


# ==========================================
# 5. FILL FORM USING PYTHON + PLAYWRIGHT
# ==========================================

def fill_form(page, fields, mapping):

    locator = page.locator(
        "form input, form textarea, form select"
    )

    valid_indexes = {
        field["index"]: field for field in fields
    }

    completed = set()

    for item in mapping["mappings"]:

        index = item["index"]
        value = item["value"]

        # Validate AI output
        if index not in valid_indexes:
            print("Skipping invalid index:", index)
            continue

        if index in completed or not value:
            continue

        field = valid_indexes[index]

        element = locator.nth(index)

        # Validate dropdown option
        if field["tag"] == "select":

            valid_values = [
                option["value"]
                for option in field["options"]
            ]

            if value not in valid_values:
                print("Invalid dropdown option:", value)
                continue

            element.select_option(value=value)

        else:
            element.fill(value)

        completed.add(index)

        print(
            f"Filled: {field['label']} = {value}"
        )


# ==========================================
# 6. MAIN EXECUTION
# ==========================================

with sync_playwright() as p:

    browser = p.chromium.launch(
        channel="chrome",
        headless=False
    )

    try:

        page = browser.new_page()

        # Open practice form
        page.goto(
            "https://demoqa.com/automation-practice-form",
            wait_until="domcontentloaded"
        )

        print("\nWebsite opened!")

        # Extract form metadata
        fields = extract_form_fields(page)

        print("\nFIELDS DETECTED:")
        print(json.dumps(fields, indent=2))

        # Send one request to AI
        print("\nSending fields to AI...")

        mapping = get_ai_mapping(
            fields,
            customer_data
        )

        print("\nAI FIELD MAPPING:")
        print(json.dumps(mapping, indent=2))

        # Fill the form
        print("\nFilling form...")

        fill_form(
            page,
            fields,
            mapping
        )

        print("\nForm filling completed!")

        # Human review
        input(
            "\nReview the form in Chrome. "
            "Press ENTER to close..."
        )

    finally:

        browser.close()
