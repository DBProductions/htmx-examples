from .utils import take_screenshot_half_size


def test_htmx_scrolling(server, page):
    page.locator("#navScrolling").click()
    page.wait_for_selector(".card")

    take_screenshot_half_size(page, "./screenshots/scrolling.png", False)

    row = page.locator("#content")
    cell = row.locator(".card")

    assert cell.count() == 22

    page.mouse.wheel(0, 1200)
    page.wait_for_timeout(700)

    assert cell.count() == 33

    page.mouse.wheel(0, 2400)
    page.wait_for_timeout(700)

    assert cell.count() == 44
