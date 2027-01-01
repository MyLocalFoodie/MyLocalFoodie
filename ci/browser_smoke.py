"""Run against the local production process using desktop and mobile viewports."""

import os
import secrets
from datetime import datetime
from urllib.parse import urljoin
import bcrypt
from pymongo import MongoClient
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service


def check_recipe_retry(browser, db, payroll):
    """Ingredients keep their costs when saving again after the photo failed."""
    recipe_id = "smoke-" + secrets.token_hex(8)
    rows = [
        {"name": name, "qty": 1, "ru": "kg", "ruc": 2, "subtotal": 2}
        for name in ("Flour", "Salt")
    ]
    db.recipes.insert_one(
        {
            "recipe_id": recipe_id,
            "title": "Smoke",
            "name": "Smoke",
            "payroll_id": payroll,
            "ingredients": rows,
            "updated_at": datetime(2026, 1, 1),
        }
    )
    wait = WebDriverWait(browser, 10)
    here = browser.current_url
    try:
        browser.get(urljoin(here, f"/recipes/{recipe_id}/edit"))
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-remove-row]")))
        browser.execute_script(
            """
            document.querySelector('#ingredients [data-remove-row]').click();
            window.RecipePhoto = { save: () => Promise.reject(new Error('No photo')) };
            document.getElementById('recipe-edit').requestSubmit();
            """
        )
        wait.until(EC.text_to_be_present_in_element((By.ID, "recipe-error"), "No photo"))
        browser.execute_script(
            """
            delete window.RecipePhoto;
            document.getElementById('recipe-edit').requestSubmit();
            """
        )
        wait.until(EC.url_matches(f"/recipes/{recipe_id}$"))
        assert db.recipes.find_one({"recipe_id": recipe_id})["ingredients"] == rows[1:]
        print("Saving a recipe again after a failed photo passed")
    finally:
        for name in ("recipes", "global_recipes"):
            db[name].delete_one({"recipe_id": recipe_id})
    browser.get(here)


def check_account(browser):
    """Use only the isolated local database configured in ci/smoke.sh."""

    def visible(selector):
        return WebDriverWait(browser, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
        )

    def submit(proof, new_password):
        visible("[name=proof]").send_keys(proof)
        for name in ("password", "confirm"):
            visible(f"[name={name}]").send_keys(new_password)
        visible("button[type=submit]").click()
        return visible("code").text

    with MongoClient("mongodb://127.0.0.1:27017") as client:
        users = client.food_smoke_test.business_users
        password = secrets.token_urlsafe(20)
        payroll = f"DK-{secrets.randbelow(1000000):06d}"
        oid = users.insert_one(
            {
                "payroll_id": payroll,
                "company_id": "Smoke",
                "preferred_name": "O'Neil",
                "password": bcrypt.hashpw(
                    password.encode(), bcrypt.gensalt(4)
                ).decode(),
            }
        ).inserted_id
        try:
            visible("[name=user_id]").send_keys(payroll.replace("-", ""))
            visible("#password").send_keys(password)
            visible(".login-btn").click()
            menu = ".app-menu-side"
            WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, menu))
            )
            check_recipe_retry(browser, client.food_smoke_test, payroll)
            if not browser.find_element(By.CSS_SELECTOR, menu).is_displayed():
                visible("#drawer-open").click()
                menu = "#drawer"
            visible(f"{menu} summary").click()
            visible(f"{menu} a[href='/settings/security']").click()
            code = submit(password, "Change1!" + secrets.token_hex(12))
            assert len(code) == 43
            visible("main a").click()
            visible(".recovery-link").click()
            assert submit(code, "Recover2!" + secrets.token_hex(12)) != code
            print("Dashboard navigation, password change and recovery passed")
        finally:
            users.delete_one({"_id": oid})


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
            browser.execute_cdp_cmd(
                "Emulation.setDeviceMetricsOverride",
                {
                    "width": width,
                    "height": height,
                    "deviceScaleFactor": 1,
                    "mobile": width < 600,
                },
            )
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
                assert abs(login.rect[key] - google.rect[key]) <= 1, (
                    width,
                    login.rect,
                    google.rect,
                )
            toggle = browser.find_element(By.ID, "toggle-password")
            password = form.find_element(By.NAME, "password")
            for expected in ("text", "password"):
                toggle.click()
                assert password.get_attribute("type") == expected
            login.click()
            assert browser.switch_to.active_element.get_attribute("name") == "user_id"
            assert browser.execute_script(
                "return document.documentElement.scrollWidth <= innerWidth"
            )
            print("Sign-in form passed", width, height)
        check_account(browser)


if __name__ == "__main__":
    main()
