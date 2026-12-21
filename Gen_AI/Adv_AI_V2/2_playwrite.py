
from playwright.sync_api import sync_playwright

with sync_playwright() as p:

    # Launch Chrome
    browser = p.chromium.launch(
        channel="chrome",
        headless=False
    )

    page = browser.new_page()

    # Open online form
    page.goto(
        "https://demoqa.com/automation-practice-form"
    )

    # Fill text fields
    page.locator("#firstName").fill("John")
    page.locator("#lastName").fill("Smith")

    page.locator("#userEmail").fill(
        "john@example.com"
    )

    # Select gender
    page.locator("label[for='gender-radio-1']").click()

    # Enter mobile number
    page.locator("#userNumber").fill("9876543210")

    # Enter date of birth
    page.locator("#dateOfBirthInput").click()

    # Select date using keyboard
    page.locator("#dateOfBirthInput").press("Control+A")
    page.locator("#dateOfBirthInput").fill("15 Jul 1995")

    # Fill address
    page.locator("#currentAddress").fill(
        "Dubai, United Arab Emirates"
    )

    print("Form filled successfully!")

    # Do not submit automatically
    input("Review the form, then press ENTER to close...")

    browser.close()
