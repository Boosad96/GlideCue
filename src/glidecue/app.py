"""GlideCue desktop entry point."""

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLineEdit,
    QWidget,
)

from . import desktop, engine, planner
from .planner import Problem
from .ui import STYLE, Preview, Waves, box, button, frame, icon, label


def dialog(title, parent=None, width=480):
    w = QDialog(parent)
    w.setWindowTitle("GlideCue  /  " + title)
    w.setMinimumWidth(width)
    layout = box(w, 24, 14)
    layout.addWidget(label(title, "heading"))
    return w, layout


def note(layout, text):
    w = label(text, "muted")
    w.setWordWrap(True)
    layout.addWidget(w)
    return w


def choices(layout, confirm):
    row = box(horizontal=True)
    layout.addLayout(row)
    row.addStretch()
    w = layout.parentWidget()
    row.addWidget(button("Cancel", w.reject))
    yes = button(confirm, w.accept, "primary")
    row.addWidget(yes)
    return yes


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("GlideCue")
        self.resize(810, 584)
        self.setMinimumWidth(690)
        self.key = os.environ.get("OPENAI_API_KEY", "")
        self.service = os.environ.get("GLIDECUE_URL", "").rstrip("/")
        self.token = os.environ.get("GLIDECUE_TOKEN", "")
        self.workers = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        content = box(self, 32, 14)
        bar = box(horizontal=True)
        mark = label("")
        mark.setPixmap(icon("logo").pixmap(32, 32))
        bar.addWidget(mark)
        bar.addWidget(label("GlideCue", "brand"))
        bar.addStretch()
        self.badge = label("", "badge")
        bar.addWidget(self.badge)
        bar.addSpacing(8)
        bar.addWidget(button(" Settings", self.settings, "subtle", "settings"))
        content.addLayout(bar)
        hero = Waves()
        hero.setMinimumHeight(130)
        hero_box = box(hero, 0, 5)
        hero_box.addStretch()
        hero_box.addWidget(label("How can I help?", "title"))
        hero_box.addWidget(
            label("Give your Windows agent a task to complete.", "muted")
        )
        hero_box.addStretch()
        content.addWidget(hero, 2)
        panel = frame()
        editor = box(panel, 18, 17)
        self.goal = QLineEdit()
        self.goal.setObjectName("goal")
        self.goal.setMaxLength(500)
        self.goal.returnPressed.connect(self.start)
        editor.addWidget(self.goal)
        controls = box(horizontal=True)
        controls.addWidget(label("F8   •   Emergency stop", "muted"))
        controls.addStretch()
        microphone = button("", self.record, "", "mic")
        microphone.setAccessibleName("Record voice command")
        microphone.setToolTip("Record up to 15 seconds")
        controls.addWidget(microphone)
        go = button(" Run task", self.start, "primary", "arrow", "#132c28")
        controls.addWidget(go)
        editor.addLayout(controls)
        content.addWidget(panel)
        content.addSpacing(10)
        content.addWidget(label("EXAMPLE TASKS", "eyebrow"))
        cards = box(horizontal=True)
        for title, command, symbol, color in [
            (
                "Search the web",
                "Open the browser and search for lunar eclipse dates",
                "click",
                "#75eccd",
            ),
            (
                "Fill a form",
                "Fill the visible form with sample data. Do not submit.",
                "scroll",
                "#93baff",
            ),
            (
                "Write a note",
                "Open Notepad and write a short checklist for tomorrow.",
                "type",
                "#c2a5ff",
            ),
        ]:
            cards.addWidget(
                button(
                    "  " + title,
                    lambda _, c=command: self.example(c),
                    "card",
                    symbol,
                    color,
                ),
                1,
            )
        content.addLayout(cards)
        content.addStretch()
        footer = box(horizontal=True)
        lock = label("")
        lock.setPixmap(icon("shield", "#77d2ba").pixmap(18, 18))
        footer.addWidget(lock)
        self.status = label("", "muted")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(42)
        footer.addWidget(self.status, 1)
        footer.addWidget(button("Action logs", self.logs, "subtle"))
        content.addLayout(footer)
        self.refresh()

    def refresh(self):
        self.badge.setText(
            "●  "
            + (
                "Pro configured"
                if self.service and self.token
                else "API configured"
                if self.key
                else "Setup needed"
            )
        )
        self.goal.setPlaceholderText("Open Notepad and write a short shopping list")
        self.status.setText(
            "Routine actions run automatically. Stay present and press F8 to stop."
        )

    def example(self, command):
        self.goal.setText(command)
        self.goal.setFocus()

    def logs(self):
        folder = engine.Journal().path.parent
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            self.status.setText(str(folder))

    def settings(self):
        w, layout = dialog("Settings", self)
        note(
            layout,
            "Credentials stay in memory for this session. Choose your own key or a hosted account.",
        )
        fields = []
        for name, value, secret in [
            ("OpenAI API key", self.key, True),
            ("Pro service origin (HTTPS)", self.service, False),
            ("Pro access token", self.token, True),
        ]:
            layout.addWidget(label(name))
            field = QLineEdit(value)
            if secret:
                field.setEchoMode(QLineEdit.Password)
            fields.append(field)
            layout.addWidget(field)
        note(
            layout,
            "Pro takes precedence when configured. Use a trusted provider only. Never enter an OpenAI key in the token field.",
        )
        choices(layout, "Apply")
        if w.exec():
            key, url, token = [field.text().strip() for field in fields]
            try:
                if url or token:
                    url = planner.origin(url.rstrip("/"))
                    if not token.startswith("gc_"):
                        raise Problem("Enter a Pro token beginning with gc_.")
                self.key, self.service, self.token = key, url, token
                self.refresh()
            except Problem as err:
                self.status.setText(str(err))

    def provider(self):
        if self.service and self.token:
            if not self.token.startswith("gc_"):
                raise Problem("Invalid Pro token.")
            return self.token, planner.origin(self.service)
        if not self.key:
            raise Problem("Add an API key or Pro token in Settings.")
        return self.key, ""

    def request(self, fn):
        w, layout = dialog("Waiting for the assistant", None)
        note(
            layout,
            "Stop discards the reply. A request already sent may still incur usage.",
        )
        layout.addWidget(button("Stop", w.reject))
        result = self.workers.submit(fn)
        timer = QTimer(w)
        timer.timeout.connect(lambda: w.accept() if result.done() else None)
        timer.start(80)
        accepted = w.exec()
        timer.stop()
        if not accepted:
            result.cancel()
            raise Problem("Stopped. No desktop action taken.")
        return result.result()

    def record(self):
        if self.busy:
            return
        self.busy = True
        try:
            if not self.key and not (self.token and self.service):
                self.settings()
            key, url = self.provider()
            from .voice import Recorder

            w, layout = dialog("Listening…", self)
            note(
                layout,
                "Up to 15 seconds. Send this recording to "
                + (url or "OpenAI")
                + " for transcription? Review the text before previewing.",
            )
            choices(layout, "Stop and transcribe")
            timeout = QTimer(w)
            timeout.setSingleShot(True)
            timeout.timeout.connect(w.reject)
            recorder = Recorder()
            timeout.start(15000)
            accepted = w.exec()
            timeout.stop()
            if not accepted:
                recorder.source.stop()
                raise Problem("Recording discarded.")
            wav = recorder.finish()
            text = self.request(lambda: planner.transcribe(key, wav, url))
            self.goal.setText(text)
            self.status.setText("Review the transcript, then preview your step.")
        except Problem as err:
            self.status.setText(str(err))
        except Exception:
            self.status.setText(
                "Unable to transcribe. Check your microphone and credentials."
            )
        finally:
            self.busy = False

    def start(self):
        if self.busy:
            return
        goal = self.goal.text().strip()
        if not planner.clean(goal, 500):
            self.status.setText("Enter a task to run.")
            return
        if sys.platform != "win32":
            self.status.setText("The automatic desktop agent needs Windows 10 or 11.")
            return
        if not self.key and not self.token:
            self.settings()
        try:
            key, url = self.provider()
            w, layout = dialog("Run this task automatically?", self)
            note(layout, goal)
            note(
                layout,
                "This will send repeated full-screen images and your task to "
                + (url + " and OpenAI" if url else "OpenAI")
                + ". Up to 20 steps or 4 minutes. Usage charges may apply.",
            )
            note(
                layout,
                "Close private windows first. The agent will click and type automatically. It asks about detected sensitive actions and Enter. Detection can miss risks. Stay present and press F8 to stop. Local action logs may include visible labels.",
            )
            choices(layout, "Start agent")
            if not w.exec():
                return
            self.busy = True
            self.hide()
            with desktop.Emergency() as stop:
                self.stop = stop
                desktop.pause(0.65, stop)
                driver = desktop.Windows(stop)
                log = engine.Journal()

                def decide(task, frame, history):
                    png = desktop.encode(desktop.scaled(frame.image))
                    job = self.workers.submit(
                        planner.plan, key, task, png, list(history), "windows", url
                    )
                    while not job.done():
                        if stop.wait(0.04):
                            job.cancel()
                            raise Problem("Emergency stop. Pending reply discarded.")
                        QApplication.processEvents()
                    return job.result()

                outcome, reason = engine.run(
                    goal, driver, decide, self.confirm, log, stop
                )
                self.status.setText(
                    ("Agent reports completion. " if outcome == "done" else "Stopped. ")
                    + reason
                )
        except Problem as exc:
            self.status.setText(str(exc))
        except Exception as exc:
            self.status.setText(
                f"Stopped safely after {type(exc).__name__}. Check the action log and target application."
            )
        finally:
            self.busy = False
            self.show()
            self.raise_()
            self.activateWindow()

    def confirm(self, action, frame, control):
        w, layout = dialog("Approval required", None, 650)
        w.resize(780, 590)
        view = Preview(frame.image, False)
        if action.kind == "click":
            view.target = (action.x, action.y)
        layout.addWidget(view, 1)
        note(
            layout,
            f"{action.kind.upper()} {action.value} • {action.target} • {action.risk}",
        )
        note(layout, action.reason)
        note(layout, "Detected control • " + (control or "Unknown"))
        yes = choices(layout, "Approve once")
        yes.setFocusPolicy(Qt.NoFocus)
        timer = QTimer(w)
        timer.timeout.connect(lambda: w.reject() if self.stop.is_set() else None)
        timer.start(50)
        allowed = w.exec()
        timer.stop()
        desktop.pause(0.5, self.stop)
        return bool(allowed)

    def closeEvent(self, event):
        self.workers.shutdown(wait=False, cancel_futures=True)
        QApplication.quit()


def make_app():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setFont(QFont("Open Sans" if sys.platform == "linux" else app.font().family()))
    app.setStyleSheet(STYLE)
    app.setWindowIcon(icon("logo"))
    return app


def main():
    parser = argparse.ArgumentParser(
        description="Start the GlideCue desktop assistant."
    )
    parser.add_argument("--version", action="version", version="GlideCue 0.2.0")
    parser.parse_args()
    app = make_app()
    window = Window()
    window.show()
    sys.exit(app.exec())
