"""Open the live app in a real browser so Streamlit Community Cloud doesn't put it to sleep."""
from playwright.sync_api import sync_playwright

URL = "https://shadowfleet-av.streamlit.app/"

with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(URL, timeout=90_000)
    page.wait_for_timeout(5_000)
    wake = page.get_by_role("button", name="Yes, get this app back up!")
    if wake.count():
        print("App was asleep, waking it up")
        wake.click()
        page.wait_for_timeout(60_000)
    else:
        print("App is awake")
