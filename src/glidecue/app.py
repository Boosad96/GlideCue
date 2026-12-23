"""GlideCue desktop entry point."""

import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QLineEdit,
    QWidget,
)

from . import desktop, planner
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
            label("Guide or control your desktop, one step at a time.", "muted")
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
        switch = frame("mode")
        buttons = box(switch, 4, 0, True)
        self.modes = QButtonGroup(self)
        self.guide = button(" Guide me", lambda: None, "segment", "guide")
        self.act = button(" Take action", lambda: None, "segment", "click")
        for b in (self.guide, self.act):
            b.setCheckable(True)
            self.modes.addButton(b)
            buttons.addWidget(b)
        self.guide.setChecked(True)
        controls.addWidget(switch)
        controls.addStretch()
        microphone = button("", self.record, "", "mic")
        microphone.setAccessibleName("Record voice command")
        microphone.setToolTip("Record up to 15 seconds")
        controls.addWidget(microphone)
        go = button(" Preview step", self.start, "primary", "arrow", "#132c28")
        controls.addWidget(go)
        editor.addLayout(controls)
        content.addWidget(panel)
        content.addSpacing(10)
        content.addWidget(label("QUICK COMMANDS", "eyebrow"))
        cards = box(horizontal=True)
        for title, command, symbol, color in [
            ("Pick a target", "Click", "click", "#75eccd"),
            ("Scroll down", "Scroll down", "scroll", "#93baff"),
            ("Type text", "Type ", "type", "#c2a5ff"),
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
        footer.addWidget(button("How it works", self.help, "subtle"))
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
                else "Offline mode"
            )
        )
        self.goal.setPlaceholderText(
            "Where can I change the theme?"
            if self.token and self.service or self.key
            else "Try “Point at 500, 500” or choose a command below"
        )
        self.status.setText(
            "Each action needs your approval. Screenshots stay local until shared."
        )

    def example(self, command):
        self.goal.setText(command)
        self.act.setChecked(True)
        self.goal.setFocus()
        self.status.setText(
            "Add the text to type, then preview and select a field."
            if command == "Type "
            else "Preview your screen, then select a spot for this action."
        )

    def help(self):
        w, layout = dialog("Your first step", self)
        for head, body in [
            (
                "01    Try it offline",
                "Leave Guide me selected. Enter Point at 500, 500 and preview the center of your display. Coordinates run from 0 to 1000.",
            ),
            (
                "02    Select a target",
                "Quick commands switch to Take action. Try Click, Scroll up, Scroll down, or Type Hello. Pick a spot on the preview and check it carefully. Use a blank document to practice.",
            ),
            (
                "03    Ask in your own words",
                "In Settings add your API key or Pro credentials for voice and visual guidance. Hide private content before sharing. Press Esc in a dialog to cancel before approval.",
            ),
        ]:
            layout.addWidget(label(head))
            note(layout, body)
        layout.addWidget(button("Got it", w.accept, "primary"))
        w.exec()

    def settings(self):
        w, layout = dialog("Settings", self)
        note(
            layout,
            "Credentials stay in memory for this session. Leave all fields empty for offline commands.",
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
            raise Problem(
                "Add an API key in Settings, or use an offline quick command."
            )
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
        if not planner.clean(goal, 500) or goal.lower() == "type":
            self.status.setText("Enter a command first. For example, Type Hello")
            return
        guide = self.guide.isChecked()
        try:
            step = planner.local(goal, guide)
            provider = None if step else self.provider()
        except Problem as err:
            self.status.setText(str(err))
            return
        self.busy = True
        self.hide()
        QTimer.singleShot(450, lambda: self.preview(goal, guide, step, provider))

    def screen_dialog(self, title, image, pick):
        screen = QApplication.primaryScreen().availableGeometry()
        w, layout = dialog(title, None, min(620, int(screen.width() * 0.85)))
        w.resize(
            min(1100, int(screen.width() * 0.92)), min(850, int(screen.height() * 0.9))
        )
        view = Preview(image, pick)
        layout.addWidget(view, 1)
        return w, layout, view

    def preview(self, goal, guide, step, provider):
        try:
            image = desktop.capture()
            started = time.monotonic()
            if provider:
                key, url = provider
                small = desktop.scaled(image)
                w, layout, _ = self.screen_dialog("Review before sharing", small, False)
                note(
                    layout,
                    "Send this screen and your request to "
                    + (url + " and OpenAI" if url else "OpenAI")
                    + "? Hide private content first. API charges or plan limits may apply.",
                )
                note(layout, goal)
                choices(layout, "Share this screen")
                if not w.exec():
                    raise Problem("Canceled before upload.")
                png = desktop.encode(small)
                step = self.request(lambda: planner.plan(key, goal, png, guide, url))
            if step.kind == "answer":
                w, layout = dialog("Assistant reply")
                note(layout, step.hint)
                layout.addWidget(button("Done", w.accept, "primary"))
                w.exec()
                raise Problem("Guidance finished. No input sent.")
            readonly = guide or step.kind == "point"
            w, layout, view = self.screen_dialog(
                "Guide • screen snapshot" if readonly else "Review one action",
                image,
                True,
            )
            note(
                layout,
                step.hint
                if provider
                else "Select a spot to move the marker. Esc cancels this step.",
            )
            detail = note(layout, "Pick a target in the screenshot.")
            if step.literal:
                note(
                    layout,
                    "Click the field and type this exact text without pressing Enter",
                )
                note(layout, step.literal)
            yes = choices(layout, "Done" if readonly else "Approve " + step.kind)
            yes.setEnabled(False)

            def select(x, y):
                nonlocal step
                step = replace(step, x=x, y=y)
                view.target = (x, y)
                view.update()
                px, py = desktop.pixels(step, image)
                detail.setText(
                    f"{step.kind.capitalize()}  •  {px}, {py} px   /   {image.width()} × {image.height()}"
                    + (
                        "   •   No input will be sent"
                        if readonly
                        else "   •   Verify the marker before approving"
                    )
                )
                yes.setEnabled(True)

            view.picked.connect(select)
            if step.x >= 0:
                select(step.x, step.y)
            if not w.exec():
                raise Problem("Canceled. No desktop action taken.")
            if readonly:
                raise Problem("Guidance finished. No input sent.")
            QTimer.singleShot(350, lambda: self.dispatch(step, image, started))
        except Problem as err:
            self.finish(str(err))
        except Exception:
            self.finish("Preview failed. Check display and API access.")

    def dispatch(self, step, image, started):
        try:
            desktop.execute(step, image, started)
            self.finish(
                f"{step.kind.capitalize()} sent. Check the target app before continuing."
            )
        except Problem as err:
            self.finish(str(err))
        except Exception:
            self.finish(
                "Input may be incomplete. Check the app and accessibility permissions."
            )

    def finish(self, message):
        self.status.setText(message)
        self.busy = False
        self.show()
        self.raise_()
        self.activateWindow()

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
    parser.add_argument("--version", action="version", version="GlideCue 0.1.0")
    parser.parse_args()
    app = make_app()
    window = Window()
    window.show()
    sys.exit(app.exec())
