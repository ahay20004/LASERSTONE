"""Real browser smoke tests for bilingual static preview, not a substitute for owner visual signoff."""
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = (Path(__file__).resolve().parent / "site" / "index.html").as_uri()

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for viewport in ({"width": 390, "height": 844}, {"width": 1366, "height": 768}):
            page = browser.new_page(viewport=viewport)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.clock.install()
            page.goto(SITE)
            assert page.locator("html").get_attribute("lang") in ("en", "ar")
            assert page.locator("#main").count() == 1
            welcome = page.locator("#public-welcome-title")
            assert welcome.is_visible()
            resonator = page.locator(".public-resonator svg")
            assert resonator.is_visible()
            bounds = resonator.bounding_box()
            assert bounds and bounds["x"] >= 0
            assert bounds["x"] + bounds["width"] <= viewport["width"]
            assert resonator.locator("#ls-hr-mirror").count() == 1
            assert resonator.locator("#ls-oc-mirror").count() == 1
            mirror = resonator.locator("#ls-hr-mirror")
            pump = resonator.locator(".laser-pump").first
            original_geometry = mirror.get_attribute("d")
            original_color = pump.get_attribute("stroke")
            page.clock.run_for(3300)
            assert mirror.get_attribute("d") != original_geometry
            assert pump.get_attribute("stroke") != original_color
            assert pump.get_attribute("stroke") == resonator.locator(".laser-output").first.get_attribute("stroke")
            assert welcome.inner_text() == "Welcome to LASERSTONE™"
            assert page.locator("#language-select").count() == 1
            page.locator("#language-select").select_option("ar")
            assert page.locator("html").get_attribute("dir") == "rtl"
            assert page.locator("html").get_attribute("lang") == "ar"
            assert welcome.inner_text() == "مرحبًا بكم في LASERSTONE™"
            page.reload()
            assert page.locator("html").get_attribute("dir") == "rtl"
            page.locator("#language-select").select_option("en")
            assert page.locator("html").get_attribute("dir") == "ltr"
            assert page.locator("html").get_attribute("lang") == "en"
            assert welcome.inner_text() == "Welcome to LASERSTONE™"
            assert not errors, errors
            page.close()
        browser.close()
    print("PASS: Chromium RTL/LTR, language persistence, desktop/mobile and JS runtime smoke checks")

if __name__ == "__main__":
    main()
