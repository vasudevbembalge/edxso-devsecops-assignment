import os, subprocess, tempfile, secrets, time
from playwright.sync_api import sync_playwright
from auth import token

with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
    os.environ.update(SECRET=secrets.token_hex(), DB=d + "/demo.db")
    api = subprocess.Popen(["python", "api.py"])
    worker = subprocess.Popen(["python", "core.py"])
    try:
        time.sleep(1)
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
        page = browser.new_page()

        def inspect(r):
            assert token(1) not in r.url
            print(r.method, r.url, flush=True)

        page.on("request", inspect)
        page.goto("http://127.0.0.1:8000")
        for path in ["/", "/ui.js"]:
            data = page.request.get("http://127.0.0.1:8000" + path).text()
            assert not any(
                x in data for x in (token(1), token("ops"), os.environ["SECRET"])
            )
        page.fill("#key", token(1))
        page.click("#go")
        page.locator("#msg").filter(has_text="done").wait_for(timeout=42000)
        page.route("**/api/generate", lambda route: route.abort())
        page.click("#go")
        page.wait_for_timeout(500)
        page.fill("#key", token("ops"))
        page.click("#ops")
        page.wait_for_selector("aside")
        page.screenshot(path="evidence/firing.png")
        print("PASS live completion and browser failure alert")
        browser.close()
    finally:
        api.terminate()
        worker.terminate()
