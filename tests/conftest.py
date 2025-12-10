import os
import sys
import pytest
from pathlib import Path
from playwright.sync_api import sync_playwright
import uvicorn
from threading import Thread
import time

root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from main import app

@pytest.fixture(scope="session")
def server():
    # Enable mock mode for tests
    os.environ["MOCK_RANDOMUSER"] = "true"
    def run_server():
        uvicorn.run(app, host="localhost", port=8000, log_level="warning")

    thread = Thread(target=run_server, daemon=True)
    thread.start()
    time.sleep(2)  # Wait for server to start
    yield
    thread.join(timeout=1)

@pytest.fixture(scope="function")
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        page.goto("http://localhost:8000/")
        page.wait_for_timeout(500)  # Wait for htmx:afterSwap delay

        cookies = page.context.cookies()
        session_cookie = next((c for c in cookies if c["name"] == "cookie"), None)
        assert session_cookie is not None, "Session cookie 'cookie' is missing"
        assert len(session_cookie["value"]) > 0, "Session cookie value is empty"

        yield page

        context.close()
        browser.close()
