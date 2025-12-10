from playwright.sync_api import expect
from .utils import take_screenshot_half_size


def test_htmx_table_default(server, page):
    # `server` ensures backend is running; `page` gives browser automation
    page.locator("#navDataTable").click()
    page.wait_for_selector("#table")  # better than timeout

    take_screenshot_half_size(page, "./screenshots/data-table.png")

    expect(page.locator('#searchInput')).to_have_value('')
    expect(page.locator("#table")).to_be_visible()

    cells = page.locator("#table thead th")
    assert cells.count() == 5

    expect(cells.nth(1)).to_have_text("Name")
    expect(cells.nth(2)).to_have_text("Email")
    expect(cells.nth(3)).to_have_text("Status")

    row_count = page.locator("#table tbody tr").count()
    assert row_count == 9

def test_htmx_table_search(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300) # Wait for htmx:afterSwap delay

    row = page.locator("#table tbody tr")
    cell = row.locator("td").nth(0)
    assert cell.inner_text() != 'No user'

    page.locator('#searchInput').type('123')
    page.wait_for_timeout(300)
    expect(page.locator('#searchInput')).to_have_value('123')

    row = page.locator("#table tbody tr")
    cell = row.locator("td").nth(0)
    assert cell.inner_text() == 'No user'

def test_htmx_table_sort(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300)

    rows = page.locator("#table tbody tr")
    cells = rows.locator("td")

    first_text = cells.nth(1).inner_text().strip()
    second_text = cells.nth(7).inner_text().strip()

    assert first_text != second_text

    page.locator('#table > thead > tr > th:nth-child(1)').click()

    first_row = page.locator("#table thead tr")
    cells = first_row.locator("th")
    expect(cells.nth(1)).to_have_text("Name")
    expect(cells.nth(2)).to_have_text("Email")

    cells.nth(1).click()

    page.wait_for_timeout(300)

    first_text_changed = cells.nth(1).inner_text().strip()
    second_text_changed = cells.nth(2).inner_text().strip()

    assert first_text != first_text_changed
    assert second_text != second_text_changed

def test_htmx_table_pagination(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300)

    rows = page.locator("#table > tbody > tr:nth-child(9)")
    cells = rows.locator("td")
    second_cell = cells.nth(1)
    c = second_cell.locator("button")
    first_text = c.nth(0).inner_text().strip()
    second_text = c.nth(1).inner_text().strip()

    assert first_text == 'First'
    assert second_text == '1'

def test_htmx_table_add_data(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300)

    page.locator("#addEntry").click()
    page.wait_for_timeout(500)

    expect(page.locator("#modal")).to_be_visible()

    name_input = page.locator('#modal > div.modal-content > div:nth-child(3) > input')
    email_input = page.locator('#modal > div.modal-content > div:nth-child(4) > input')

    assert name_input.input_value() == ""
    assert email_input.input_value() == ""

    name_input.fill("Testname")

    page.locator('#modal > div.modal-content > div:nth-child(5) > button:nth-child(2)').click()

    take_screenshot_half_size(page, "./screenshots/data-table-add.png", False)

    email_input.fill("test@test.com")

    page.locator('#modal > div.modal-content > div:nth-child(5) > button:nth-child(2)').click()

    page.locator('#searchInput').type('Testname')
    page.wait_for_timeout(300)

    row = page.locator("#table tbody tr")
    nameCell = row.locator("td").nth(1)
    emailCell = row.locator("td").nth(2)

    assert nameCell.inner_text() == 'Testname'
    assert emailCell.inner_text() == 'test@test.com'

def test_htmx_table_edit_data(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300)

    page.locator('#table > tbody > tr:nth-child(1) > td:nth-child(5) > button.btn-sm').click()
    page.wait_for_timeout(500)

    expect(page.locator("#modal")).to_be_visible()

    name_input = page.locator('#modal > div.modal-content > div:nth-child(3) > input')
    email_input = page.locator('#modal > div.modal-content > div:nth-child(4) > input')

    assert name_input.input_value() != ""
    assert email_input.input_value() != ""

    name_input.fill("Testname")
    email_input.fill("test@test.com")

    page.locator('#modal > div.modal-content > div:nth-child(5) > button:nth-child(2)').click()

    page.locator('#searchInput').type('Testname')
    page.wait_for_timeout(300)

    row = page.locator("#table tbody tr")
    nameCell = row.locator("td").nth(1)
    emailCell = row.locator("td").nth(2)

    assert nameCell.inner_text() == 'Testname'
    assert emailCell.inner_text() == 'test@test.com'

def test_htmx_table_delete_data(server, page):
    page.locator("#navDataTable").click()
    page.wait_for_timeout(300)

    page.locator("#addEntry").click()
    page.wait_for_timeout(500)

    expect(page.locator("#modal")).to_be_visible()

    name_input = page.locator('#modal > div.modal-content > div:nth-child(3) > input')
    email_input = page.locator('#modal > div.modal-content > div:nth-child(4) > input')

    assert name_input.input_value() == ""
    assert email_input.input_value() == ""

    name_input.fill("DeleteTestname")
    email_input.fill("delete@test.com")

    page.locator('#modal > div.modal-content > div:nth-child(5) > button:nth-child(2)').click()

    page.locator('#searchInput').type('DeleteTestname')
    page.wait_for_timeout(300)

    page.locator('#table > tbody > tr:nth-child(1) > td:nth-child(5) > button.btn-sm-warn').click()
    page.wait_for_timeout(300)

    take_screenshot_half_size(page, "./screenshots/data-table-delete.png", False)

    page.locator('body > div > div > div.swal2-actions > button.swal2-confirm.btn-sm-warn.swal2-styled').click()
    page.wait_for_timeout(300)

    page.locator('#searchInput').type('DeleteTestname')
    page.wait_for_timeout(300)

    row = page.locator("#table tbody tr")
    cell = row.locator("td").nth(0)
    assert cell.inner_text() == 'No user'
