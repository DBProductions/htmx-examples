from playwright.sync_api import expect
from .utils import take_screenshot_half_size


def test_htmx_stream(server, page):
    page.locator("#navStream").click()
    page.wait_for_selector(".user-events")

    take_screenshot_half_size(page, "./screenshots/stream.png")

    eventsLocator = page.locator(".user-events")
    first_text = eventsLocator.locator("div").nth(0).inner_text()
    page.wait_for_timeout(1000)
    second_text = eventsLocator.locator("div").nth(0).inner_text()
    page.wait_for_timeout(1000)
    third_text = eventsLocator.locator("div").nth(0).inner_text()

    assert first_text != 'No user'
    assert first_text != second_text
    assert second_text != third_text
