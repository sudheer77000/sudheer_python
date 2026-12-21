
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:

    browser = p.chromium.launch(
        channel="chrome",
        headless=False
    )

    page = browser.new_page()

    page.goto(
        "https://demoqa.com/automation-practice-form"
    )

    # 1. Personal information
    page.locator("#firstName").fill("John")
    page.locator("#lastName").fill("Smith")

    page.locator("#userEmail").fill(
        "john@example.com"
    )

    # 2. Radio button
    page.locator(
        "label[for='gender-radio-1']"
    ).click()

    # 3. Mobile number
    page.locator("#userNumber").fill(
        "9876543210"
    )

    # 4. Date of birth
    page.locator("#dateOfBirthInput").click()
    page.locator("#dateOfBirthInput").press("Control+A")
    page.locator("#dateOfBirthInput").fill("15 Jul 1995")
    page.locator("#dateOfBirthInput").press("Enter")

    # 5. Subject autocomplete
    subject = page.locator("#subjectsInput")
    subject.fill("Maths")
    page.get_by_text("Maths", exact=True).click()

    # 6. Multiple hobbies
    page.locator(
        "label[for='hobbies-checkbox-1']"
    ).click()

    page.locator(
        "label[for='hobbies-checkbox-2']"
    ).click()

    # 7. Upload a file
    page.locator("#uploadPicture").set_input_files(
        r"C:\Users\Sudheer.Gundra\Downloads\images.jpg"
    )

    # 8. Current address
    page.locator("#currentAddress").fill(
        "Dubai, UAE"
    )

    # 9. Select state
    page.locator("#state").click()
    page.get_by_text("NCR", exact=True).click()

    # 10. Select city
    page.locator("#city").click()
    page.get_by_text("Delhi", exact=True).click()

    # Scroll to submit
    submit = page.locator("#submit")
    submit.scroll_into_view_if_needed()

    print("Form filled successfully!")

    # Review before submitting
    input("Press ENTER to submit the form...")

    submit.click()

    # Verify submission
    expect(
        page.get_by_text("Thanks for submitting the form")
    ).to_be_visible()

    print("Form submitted successfully!")

    input("Press ENTER to close Chrome...")

    browser.close()
