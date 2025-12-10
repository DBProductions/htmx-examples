from playwright.sync_api import expect
from .utils import take_screenshot_half_size


def test_htmx_form(server, page):
    page.locator("#navForm").click()
    page.wait_for_timeout(500)

    expect(page.locator("#content")).to_be_visible()

    # first step validation
    nextBtnLocator = page.locator("#nextBtn")
    emailLocator = page.locator("#emailField")
    passwordLocator = page.locator("#passwordField")

    nextBtnLocator.click()
    page.wait_for_timeout(500)

    message = emailLocator.evaluate("el => el.validationMessage")
    assert message == "Please fill out this field."

    message = passwordLocator.evaluate("el => el.validationMessage")
    assert message == "Please fill out this field."

    emailLocator.type("test.test.com")
    passwordLocator.type("secret")

    nextBtnLocator.click()
    page.wait_for_timeout(500)

    message = emailLocator.evaluate("el => el.validationMessage")
    assert (
        message
        == "Please include an '@' in the email address. 'test.test.com' is missing an '@'."
    )

    message = passwordLocator.evaluate("el => el.validationMessage")
    assert message == "Password must be at least 8 characters long."

    emailLocator.fill("brandon.campbell@example.com")
    passwordLocator.type("xsecretx")

    nextBtnLocator.click()
    page.wait_for_timeout(500)

    take_screenshot_half_size(page, "./screenshots/form-step1.png")

    message = passwordLocator.evaluate("el => el.validationMessage")
    assert message == "Password must contain uppercase, lowercase, and number."

    page.locator("#passwordField").type("Xsecretx4")

    nextBtnLocator.click()
    page.wait_for_timeout(500)

    # second step validation
    submitBtnLocator = page.locator("#submitBtn")
    submitBtnLocator.click()
    page.wait_for_timeout(500)

    page.locator("#firstNameField").type("Brandon")
    page.locator("#lastNameField").type("Campbell")
    page.locator("#phoneField").type("123456")

    submitBtnLocator.click()
    page.wait_for_timeout(300)

    take_screenshot_half_size(page, "./screenshots/form-step2.png")

    page.locator("#phoneField").type("7890")

    submitBtnLocator.click()
    page.wait_for_timeout(600)

    take_screenshot_half_size(page, "./screenshots/form-success.png")

    expect(page.locator("#accountName")).to_have_text("Brandon Campbell")
    expect(page.locator("#accountEmail")).to_have_text("brandon.campbell@example.com")
    expect(page.locator("#accountPhone")).to_have_text("1234567890")
