"""Five isolated Windows desktop scenarios. Uses deterministic decisions, never live AI."""

import os
import sys
import tempfile
import threading
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from glidecue import desktop, engine, planner

results = {}
pages = {
    "search": '<form action="/results"><input aria-label="Search" autofocus name="q"><button>Search</button></form>',
    "form": """<input aria-label="Name" autofocus id="person"><input aria-label="City" id="city">
    <script>document.oninput=()=>fetch('/filled?person='+encodeURIComponent(document.getElementById('person').value)+'&city='+encodeURIComponent(document.getElementById('city').value))</script>""",
    "draft": '<form action="/outbox"><input aria-label="To" autofocus name="to"><input name="body" aria-label="Body"><button>Send to local outbox</button></form>',
}


class LocalSite(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        body = pages.get(url.path[1:], "")
        if url.path == "/results":
            results["search"] = [
                s
                for s in ["Lunar calendar", "Weather forecast"]
                if q.get("q", [""])[0].lower() in s.lower()
            ]
            body = str(results["search"])
        if url.path == "/filled":
            results["form"] = q
        if url.path == "/outbox":
            msg = EmailMessage()
            msg["To"] = q.get("to", [""])[0]
            msg.set_content(q.get("body", [""])[0])
            output = self.server.folder / "outbox.eml"
            output.write_bytes(msg.as_bytes())
            results["draft"] = output.read_text()
            body = "Local outbox only"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(
            ("<title>Test workspace</title><h1>Local desktop test</h1>" + body).encode()
        )

    def log_message(self, *args):
        pass


def step(kind, value="", name="Field"):
    return planner.Action(kind, 500, 500, value, name, "Test scenario", "routine")


def text(value):
    return step("type", value)


def key(value, name="Key"):
    return step("key", value, name)


def main():
    if os.getenv("GITHUB_ACTIONS") != "true" or sys.platform != "win32":
        raise SystemExit("Use a disposable Windows CI worker.")
    app = QApplication([])
    folder = Path(tempfile.mkdtemp())
    http = ThreadingHTTPServer(("127.0.0.1", 0), LocalSite)
    http.folder = folder
    threading.Thread(target=http.serve_forever, daemon=True).start()
    with desktop.Emergency() as stop:
        driver = desktop.Windows(stop)

        def run(title, steps):
            def log(event, **fields):
                print(title, event, fields, flush=True)

            def authorize(action, frame, label):
                # Only simulated Enter approvals inside this runner's local test cases.
                return action.kind == "key" and action.value == "enter"

            script = iter([*steps, step("done")])
            engine.run(title, driver, lambda *_: next(script), authorize, log, stop)
            driver.settle()

        def web(page, steps):
            chrome = (
                Path(os.environ["ProgramFiles"])
                / "Google/Chrome/Application/chrome.exe"
            )
            if not chrome.exists():
                chrome = (
                    Path(os.environ["ProgramFiles(x86)"])
                    / "Microsoft/Edge/Application/msedge.exe"
                )
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=str(chrome),
                    headless=False,
                    args=["--force-renderer-accessibility"],
                )
                try:
                    tab = browser.new_page(no_viewport=True)
                    tab.goto(f"http://127.0.0.1:{http.server_port}/{page}")
                    tab.bring_to_front()
                    tab.locator("input").first.focus()
                    driver.settle()
                    shell = driver.ui.WindowControl(
                        searchDepth=1, SubName="Test workspace"
                    )
                    if shell.Exists(4):
                        shell.SetActive()
                    driver.settle()
                    title = driver.ui.GetForegroundControl().Name
                    assert "Test workspace" in title, (
                        f"Local page not active (title {title[:70]!r})"
                    )
                    tab.locator("input").first.focus()
                    driver.settle()
                    print(
                        "Browser focus",
                        driver.ui.GetFocusedControl().ControlTypeName,
                        flush=True,
                    )
                    run(page, steps)
                finally:
                    browser.close()

        failures = []

        def test_search():
            web("search", [text("lunar"), key("enter")])
            assert results.get("search") == ["Lunar calendar"]
            print("Verified local browser result", results["search"])

        def test_form():
            web("form", [text("alex"), key("tab"), text("london")])
            assert results.get("form") == {"person": ["alex"], "city": ["london"]}
            print("Verified form values", results["form"])

        def test_draft():
            web(
                "draft",
                [
                    text("test@example.invalid"),
                    key("tab"),
                    text("sample draft"),
                    key("enter", "Send to local outbox"),
                ],
            )
            assert (
                "test@example.invalid" in results["draft"]
                and "sample draft" in results["draft"]
            )
            print("Verified unsent local outbox draft", results["draft"])

        def test_rename():
            # Native edit field backed by an actual file in this worker's temp folder.
            old = folder / "before.txt"
            old.write_text("preserved")
            widget = QWidget()
            widget.setWindowTitle("Rename sample file")
            layout = QVBoxLayout(widget)
            editor = QLineEdit(old.stem)
            layout.addWidget(editor)

            def rename():
                if editor.text() == "after" and old.exists():
                    old.rename(folder / "after.txt")

            editor.returnPressed.connect(rename)
            widget.show()
            widget.raise_()
            widget.activateWindow()
            editor.setFocus()
            editor.selectAll()
            app.processEvents()
            driver.settle()
            assert desktop.foreground() == int(widget.winId())
            run("rename", [text("after"), key("enter")])
            assert (
                not old.exists() and (folder / "after.txt").read_text() == "preserved"
            )
            print("Verified before.txt -> after.txt and file contents")
            widget.hide()

        def test_note():
            run("note", [step("launch", "notes"), text("check the forecast")])
            assert "notepad" in driver.ui.GetForegroundControl().Name.lower()
            field = driver.ui.GetFocusedControl()
            try:
                content = field.GetValuePattern().Value
            except Exception:
                content = field.GetTextPattern().DocumentRange.GetText(60)
            assert "check the forecast" in content
            print("Verified native Notepad text", content)

        for test in [test_search, test_form, test_draft, test_rename, test_note]:
            try:
                test()
            except Exception as error:
                print(
                    test.__name__,
                    "FAILED",
                    type(error).__name__,
                    str(error)[:150],
                    flush=True,
                )
                failures.append(test.__name__)
        assert not failures, failures
        print("5/5 Windows tasks completed with scripted decisions.")


if __name__ == "__main__":
    main()
