"""Real Chromium acceptance; reuses installed Playwright and browser, no downloads."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audit_forecast_20261130"
BASE = os.environ.get("AAT_URL", "http://localhost:8081")


def main():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        chrome = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        options = {"executable_path": chrome} if Path(chrome).exists() else {}
        browser = p.chromium.launch(**options)
        page = browser.new_page(viewport={"width": 1280, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE)
        expect(page.locator(".coverage")).to_contain_text("168 / 168")
        expect(page.locator(".card strong").nth(0)).to_have_text("Tree / calendar")
        expect(page.locator(".card strong").nth(1)).to_have_text("Tree / history")
        page.get_by_label("Forecast model").select_option("Tree / history")
        expect(page.locator(".point")).to_contain_text("absolute error")
        week = page.get_by_label("March week")
        week.focus()
        expect(week).to_be_focused()
        week.select_option("1")
        expect(week).to_have_value("1")
        expect(page.locator(".point")).to_contain_text("2024-03-08 00:00:00")
        week.press("Tab")
        slider = page.get_by_role("slider", name="Inspect an hour")
        expect(slider).to_be_focused()
        slider.press("ArrowRight")
        expect(page.locator(".point")).to_contain_text("2024-03-08 01:00:00")
        assert "residual" in slider.get_attribute("aria-valuetext")
        slider.press("End")
        expect(page.locator(".point")).to_contain_text("2024-03-14 23:00:00")
        slider.press("Home")
        expect(page.locator(".point")).to_contain_text("2024-03-08 00:00:00")
        page.locator(".forecast").screenshot(path=str(OUT / "desktop_forecast.png"))
        week.select_option("4")
        expect(page.locator(".coverage")).to_contain_text("50 / 72")
        expect(page.locator(".forecast")).to_contain_text("22 hours in this slice have no stored prediction")
        page.get_by_role("slider").press("End")
        expect(page.locator(".point")).to_contain_text("2024-03-31 01:00:00")
        page.locator(".forecast").screenshot(path=str(OUT / "desktop_gap.png"))
        # Rapid switches must leave only the final model/week response on screen.
        for value in ["Persistence", "Tree / calendar", "Simple OLS", "Tree / history"]:
            page.get_by_label("Forecast model").select_option(value)
        week.select_option("2")
        expect(page.locator(".point")).to_contain_text("2024-03-15 00:00:00")
        expect(page.locator(".coverage")).to_contain_text("168 / 168")
        page.get_by_label("Experiment").select_option("history")
        page.get_by_role("button", name="Run comparison", exact=True).click()
        expect(page.locator(".source")).to_contain_text("Saved run", timeout=150000)
        expect(page.locator("table").first.locator("tbody tr")).to_have_count(5)
        expect(page.locator(".coverage")).to_contain_text("168 / 168")
        short_id = page.locator(".source").inner_text().split()[-1]
        opener = page.get_by_role("button", name="Open run " + short_id, exact=True)
        full_id = page.evaluate("async () => (await (await fetch('/api/runs')).json())[0].id")
        assert full_id.startswith(short_id)
        page.reload()
        expect(page.locator(".source")).to_have_text("Submission reference")
        opener.click()
        expect(page.locator(".source")).to_contain_text(short_id)
        expect(page.locator(".coverage")).to_contain_text("168 / 168")
        page.get_by_label("March week").select_option("4")
        expect(page.locator(".coverage")).to_contain_text("50 / 72")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_label("Forecast model").focus()
        page.keyboard.press("Tab")
        expect(page.get_by_label("March week")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.get_by_role("slider")).to_be_focused()
        page.keyboard.press("End")
        expect(page.locator(".point")).to_contain_text("2024-03-31 01:00:00")
        page.locator(".forecast").screenshot(path=str(OUT / "phone_forecast.png"))
        page.screenshot(path=str(OUT / "phone_page.png"), full_page=True)
        # Simulated old run: no export retained, only its genuine stored summary.
        csv_file = ROOT / "runs" / full_id / "predictions.csv"
        held = csv_file.with_suffix(".csv.browser-held")
        assert not held.exists()
        csv_file.rename(held)
        try:
            page.get_by_role("button", name="View submission reference", exact=True).click()
            opener.click()
            expect(page.locator(".coverage")).to_contain_text("Older summary preview only")
            expect(page.locator(".coverage")).to_contain_text("48 / 168")
            page.locator(".forecast").screenshot(path=str(OUT / "phone_legacy.png"))
            page.get_by_label("Forecast model").select_option("Persistence")
            expect(page.locator(".empty")).to_contain_text("No saved trace")
            expect(page.get_by_role("slider")).to_have_count(0)
            page.get_by_label("Forecast model").select_option("Tree / history")
            expect(page.locator(".coverage")).to_contain_text("48 / 168")
            page.get_by_label("March week").select_option("1")
            expect(page.locator(".empty")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        finally:
            held.rename(csv_file)
        page.get_by_role("button", name="View submission reference", exact=True).click()
        expect(page.locator(".coverage")).to_contain_text("168 / 168")
        assert not errors, errors
        receipt = dict(browser=browser.version, desktop=[1280, 960], phone=[390, 844],
                       newHistoryRun=full_id, keyboard=["Tab model/week/slider", "slider ArrowRight/Home/End"],
                       selectorTest="Native selects exercised with Playwright select_option; headless Mac popup arrow sequence was inconclusive",
                       reopenedSavedRun=True, legacySimulation="New run CSV withheld and restored in finally", pageErrors=errors)
        (OUT / "browser_receipt.json").write_text(json.dumps(receipt, indent=2))
        browser.close()
    print("PASS real Chromium: models/weeks, common scale, gap, keyboard select/Tab/slider, rapid switches, real history run, reload/reopen, phone overflow, legacy preview/unavailable model/week, no page errors")


if __name__ == "__main__":
    main()
