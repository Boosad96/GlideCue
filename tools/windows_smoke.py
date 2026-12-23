"""Dedicated Windows CI desktop only. Never inject input outside this test window."""

import ctypes
import os
import sys

from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QVBoxLayout, QWidget

from glidecue import desktop, engine, planner


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or sys.platform != "win32":
        raise SystemExit("CI desktop only")
    app = QApplication([])
    w = QWidget()
    w.setWindowTitle("Input smoke test")
    w.setGeometry(60, 60, 480, 240)
    layout = QVBoxLayout(w)
    field = QLineEdit()
    field.setAccessibleName("Note")
    layout.addWidget(field)
    button = QPushButton("Save sample")
    layout.addWidget(button)
    clicked = []
    button.clicked.connect(lambda: clicked.append(field.text()))
    w.show()
    w.raise_()
    w.activateWindow()
    app.processEvents()
    with desktop.Emergency() as stop:
        driver = desktop.Windows(stop)
        driver.settle()
        if desktop.foreground() != int(w.winId()):
            raise RuntimeError("Runner has no interactive foreground")
        frame = driver.observe()
        print("Screen", frame.image.size(), flush=True)

        def step(kind, widget, value=""):
            pos = widget.mapToGlobal(widget.rect().center())
            x = round(1000 * pos.x() / w.screen().size().width())
            y = round(1000 * pos.y() / w.screen().size().height())
            return planner.Action(kind, x, y, value, "Note", "Test input", "routine")

        actions = iter(
            [
                step("click", field),
                step("type", field, "hello world"),
                step("click", button),
                step("done", field),
            ]
        )

        def decide(*args):
            assert desktop.foreground() == int(w.winId())
            return next(actions)

        def log(event, **kw):
            print(event, kw, flush=True)

        engine.run("type a note", driver, decide, lambda *_: False, log, stop)
        assert clicked == ["hello world"], clicked
        print("Verified native click + type + click", flush=True)
        ctypes.windll.user32.keybd_event(0x77, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0x77, 0, 2, 0)
        assert stop.wait(2)
        print("Verified F8 hotkey", flush=True)


if __name__ == "__main__":
    main()
