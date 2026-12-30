"""Run against the local production process using desktop and mobile viewports."""
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service


def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-proxy-server")
    options.add_argument("--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1")
    options.page_load_strategy = "eager"
    service = Service(executable_path=os.getenv("CHROMEDRIVER"))
    with webdriver.Chrome(service=service, options=options) as browser:
        for width, height in [(1280, 900), (390, 844)]:
            browser.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 600,
            })
            browser.get(f"http://127.0.0.1:{int(os.getenv('PORT', '10000'))}/")
            assert "Sign In" in browser.title
            form = browser.find_element(By.ID, "login-form")
            assert form.get_attribute("action").endswith("/auth/login")
            assert form.find_element(By.NAME, "csrf_token").get_attribute("value")
            for name in ["user_id", "password"]:
                field = form.find_element(By.NAME, name)
                assert field.is_displayed() and field.accessible_name
            login = form.find_element(By.CSS_SELECTOR, "button[type=submit]")
            google = browser.find_element(By.ID, "google-signin-btn")
            assert google.is_displayed()
            for key in ("x", "width"):
                assert abs(login.rect[key] - google.rect[key]) <= 1, (width, login.rect, google.rect)
            login.click()
            assert browser.switch_to.active_element.get_attribute("name") == "user_id"
            assert browser.execute_script("return document.documentElement.scrollWidth <= innerWidth")
            print("Sign-in form passed", width, height)


if __name__ == "__main__":
    main()
