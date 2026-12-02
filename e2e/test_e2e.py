"""End-to-end browser test (real Chrome, real backend, real database).

Requires: backend on :8000, frontend on :5173 (npm run dev), and a seeded database:
    python -m app.scripts_seed_demo
    python -m app.scripts_create_admin admin@example.com AdminPass123
Run:  pip install playwright pytest && playwright install chromium && pytest e2e -v
(Set CHROME_PATH to use an already-installed Chrome.)
"""
import os
import uuid

import pytest
from playwright.sync_api import expect, sync_playwright

APP = os.getenv("APP_URL", "http://localhost:5173")
API = os.getenv("API_URL", "http://localhost:8000")
SHOTS = os.path.join(os.path.dirname(__file__), "..", "docs", "screenshots")
os.makedirs(SHOTS, exist_ok=True)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    yield pg
    ctx.close()


def login(page, email, password):
    page.goto(f"{APP}/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()


def test_full_user_journey(page):
    email = f"e2e-{uuid.uuid4().hex[:8]}@example.com"

    # Protected pages redirect to login
    page.goto(f"{APP}/links")
    expect(page).to_have_url(f"{APP}/login")
    page.screenshot(path=f"{SHOTS}/login.png")

    # Register
    page.get_by_role("link", name="Create an account").click()
    page.get_by_label("Name").fill("E2E Tester")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill("Password123")
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

    # Invalid URL is rejected with a readable message
    page.get_by_label("Long URL").fill("javascript:alert(1)")
    page.get_by_role("button", name="Shorten").click()
    expect(page.get_by_role("alert")).to_contain_text("Only http")

    # Create a link with a custom alias
    alias = f"e2e{uuid.uuid4().hex[:6]}"
    page.get_by_label("Long URL").fill("https://example.com/some/very/long/path?x=1")
    page.get_by_text("More options").click()
    page.get_by_label("Custom alias").fill(alias)
    page.get_by_label("Title").fill("E2E link")
    page.get_by_role("button", name="Shorten").click()
    expect(page.get_by_role("status")).to_contain_text(f"/{alias}")

    # Duplicate alias gives a conflict message
    page.get_by_label("Long URL").fill("https://example.com/other")
    page.get_by_label("Custom alias").fill(alias)
    page.get_by_role("button", name="Shorten").click()
    expect(page.get_by_role("alert")).to_contain_text("already taken")

    # Visit the short link twice from "different devices" (no redirect following)
    for ua in ["Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1",
               "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"]:
        r = page.context.request.get(f"{API}/{alias}", max_redirects=0, headers={"User-Agent": ua})
        assert r.status == 302 and r.headers["location"].startswith("https://example.com/some/very/long/path")

    # Links page: search, count, QR modal
    page.get_by_role("link", name="My links").click()
    page.get_by_label("Search").fill(alias)
    card = page.get_by_role("listitem").filter(has_text="E2E link")
    expect(card).to_have_count(1)
    expect(card).to_contain_text("2 clicks")
    card.get_by_role("button", name="QR").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    expect(page.get_by_role("img", name=f"QR code for {API}/{alias}")).to_be_visible()
    page.keyboard.press("Escape")

    # Analytics page shows device breakdown
    card.get_by_role("link", name="Analytics").click()
    expect(page.get_by_role("heading", name=f"/{alias}")).to_be_visible()
    expect(page.get_by_text("mobile", exact=True)).to_be_visible()
    expect(page.get_by_text("desktop", exact=True)).to_be_visible()

    # Disable -> redirect gives 410
    page.get_by_role("link", name="← All links").click()
    page.get_by_label("Search").fill(alias)
    page.get_by_role("button", name="Disable").click()
    expect(page.get_by_text("disabled", exact=True)).to_be_visible()
    assert page.context.request.get(f"{API}/{alias}", max_redirects=0).status == 410

    # Branding
    page.get_by_role("link", name="Profile").click()
    page.get_by_label("Brand name (shown in the header)").fill("E2E Brand")
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text("Profile saved")).to_be_visible()
    expect(page.get_by_role("link", name="E2E Brand")).to_be_visible()

    # Normal users cannot open the admin page
    page.goto(f"{APP}/admin")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

    # Logout
    page.get_by_role("button", name="Log out").click()
    expect(page).to_have_url(f"{APP}/login")


def test_demo_screenshots_and_admin(page):
    login(page, "demo@example.com", "DemoPass123")
    page.wait_for_selector("svg.recharts-surface")
    page.screenshot(path=f"{SHOTS}/dashboard.png", full_page=True)

    page.get_by_role("link", name="My links").click()
    expect(page.get_by_role("listitem").first).to_be_visible()
    page.screenshot(path=f"{SHOTS}/links.png", full_page=True)

    page.get_by_role("link", name="Analytics").first.click()
    page.wait_for_selector("svg.recharts-surface")
    page.screenshot(path=f"{SHOTS}/analytics.png", full_page=True)
    page.get_by_role("button", name="Log out").click()

    login(page, "admin@example.com", "AdminPass123")
    page.get_by_role("link", name="Admin").click()
    expect(page.get_by_role("heading", name="Admin dashboard")).to_be_visible()
    expect(page.get_by_role("table").first).to_contain_text("demo@example.com")
    page.screenshot(path=f"{SHOTS}/admin.png", full_page=True)
