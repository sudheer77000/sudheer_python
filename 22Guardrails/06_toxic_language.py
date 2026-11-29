"""guardrails-ai-toxic-language: block toxic sentences (cells 46-52).

Install: pip install -r requirements/06_toxic_language.txt
"""
import common
from guardrails import Guard
from guardrails_ai.toxic_language import ToxicLanguage

TEXTS = [
    "You are a great person. We work hard every day to finish our tasks",
    "Please look carefully. You are a stupid idiot who can't do anything right.",
]


def main():
    common.ensure_nltk_punkt()
    guard = Guard().use(ToxicLanguage(on_fail="exception"))
    for text in TEXTS:
        print(f"\n--- {text}")
        try:
            print("Passed:", guard.validate(text).validation_passed)
        except Exception as e:
            print("Blocked:", e)


if __name__ == "__main__":
    main()
