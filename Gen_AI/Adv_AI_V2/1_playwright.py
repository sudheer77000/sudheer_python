
from playwright.sync_api import sync_playwright

with sync_playwright() as p:

    # Launch Google Chrome
    browser = p.chromium.launch(
        channel="chrome",
        headless=False
    )

    # Open a new tab
    page = browser.new_page()

    # Navigate to Google
    page.goto("https://www.google.com")

    # Search for a topic
    search_box = page.locator("textarea[name='q']")

    search_box.fill("What is Agentic AI?")

    # Press Enter to search
    search_box.press("Enter")

    # Wait for search results
    page.wait_for_load_state("domcontentloaded")

    print("Search completed!")
    print("Page title:", page.title())
    print("Current URL:", page.url)

    # Keep Chrome open
    input("\nPress ENTER to close Chrome...")

    browser.close()
