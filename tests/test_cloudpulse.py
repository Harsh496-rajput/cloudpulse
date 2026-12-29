"""Browser regression tests for StudyOS scheduling and focus time.

From the repository root, run
    python -m pip install pytest playwright
    python -m playwright install chromium
    python -m pytest -q tests/test_cloudpulse.py
"""

import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    # Use an isolated origin and storage for each test. No development server required.
    app = Path(__file__).resolve().parents[1] / "index.html"
    page = browser.new_page(viewport={"width": 1150, "height": 850})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("https://app.test/", lambda route: route.fulfill(path=app))
    page.goto("https://app.test/")
    yield page
    page.close()
    assert not errors, errors


def confirm(p):
    p.once("dialog", lambda d: d.accept())


def test_removing_exam_preserves_notes_and_tasks(page):
    p = page
    assert p.is_hidden("#removeExam")
    p.fill("#task", "Study")
    p.click("#taskForm button")
    p.fill("#notes", "Review module 2")
    p.fill("#examName", "DAA")
    p.fill("#examDate", "2027-01-08")
    p.click("#examForm button")
    p.reload()
    assert p.is_visible("#removeExam")
    p.once("dialog", lambda d: d.dismiss())
    p.click("#removeExam")
    assert "DAA" in p.inner_text("#examInfo")
    confirm(p)
    p.click("#removeExam")
    assert p.inner_text("#days") == "—"
    p.reload()
    assert p.is_hidden("#removeExam") and p.inner_text("#days") == "—"
    assert (
        "Study" in p.inner_text("#tasks")
        and p.input_value("#notes") == "Review module 2"
    )


def test_breaks_do_not_count_as_study_time(page):
    page.clock.install()
    page.select_option("#duration", "5")
    page.click("#start")
    page.clock.fast_forward(301_000)
    assert page.inner_text("#clock") == "00:00"
    assert page.inner_text("#minutes") == "0"
    page.select_option("#duration", "25")
    page.click("#start")
    page.clock.fast_forward(1_501_000)
    page.clock.fast_forward(2_000)
    assert page.inner_text("#minutes") == "25"
    page.reload()
    assert page.inner_text("#minutes") == "25"
