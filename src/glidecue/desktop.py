import ctypes
import os
import re
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtWidgets import QApplication

from .planner import Problem


def capture():
    if sys.platform.startswith("linux") and (
        os.getenv("WAYLAND_DISPLAY") or QGuiApplication.platformName() != "xcb"
    ):
        raise Problem("Desktop control requires an X11 session on Linux.")
    screens = QGuiApplication.screens()
    if len(screens) != 1 or not screens[0].geometry().topLeft().isNull():
        raise Problem("Use a single display for accurate targeting.")
    image = screens[0].grabWindow(0).toImage()
    if image.isNull():
        raise Problem("Screen unavailable. Check recording permissions.")
    image.setDevicePixelRatio(1)
    return image.convertToFormat(QImage.Format.Format_RGB32)


def scaled(image):
    if max(image.width(), image.height()) > 1440:
        return image.scaled(1440, 1440, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return image


def encode(image):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    if not image.save(buf, "PNG"):
        raise Problem("Unable to prepare screenshot.")
    return bytes(buf.data())


class Emergency:
    """Register F8 on its own message queue so it works during network calls."""

    def __init__(self):
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.active = False

    def _listen(self):
        user = ctypes.windll.user32
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        self.active = bool(user.RegisterHotKey(None, 1, 0x4000, 0x77))
        self.ready.set()
        if not self.active:
            return
        msg = wintypes.MSG()
        try:
            while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x312:
                    self.stop.set()
        finally:
            user.UnregisterHotKey(None, 1)
            self.stop.set()

    def __enter__(self):
        if sys.platform != "win32":
            raise Problem("The automatic desktop agent requires Windows.")
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()
        if not self.ready.wait(3) or not self.active:
            raise Problem("F8 unavailable. Close other global hotkey tools and retry.")
        return self.stop

    def __exit__(self, *exc):
        ctypes.windll.user32.PostThreadMessageW(self.thread_id, 0x12, 0, 0)
        self.thread.join(1)


@dataclass
class Frame:
    image: QImage
    window: int

    def point(self, a):
        return round((self.image.width() - 1) * a.x / 1000), round(
            (self.image.height() - 1) * a.y / 1000
        )


def foreground():
    handle = ctypes.windll.user32.GetForegroundWindow
    handle.restype = wintypes.HWND
    return handle()


def pause(seconds, stop):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not stop.is_set():
        QApplication.processEvents()
        stop.wait(0.025)


class Windows:
    def __init__(self, stop):
        import pyautogui
        import uiautomation

        self.keys = pyautogui
        self.ui = uiautomation
        self.stop = stop

    def observe(self):
        window = foreground()
        image = capture()
        if (
            not window
            or window != foreground()
            or (image.width(), image.height()) != tuple(self.keys.size())
        ):
            raise Problem("Focus or screen geometry changed.")
        return Frame(image, window)

    def control(self, a, frame):
        if a.kind in ("launch", "wait"):
            return ""
        if foreground() != frame.window:
            raise Problem("The active window changed.")
        title = self.ui.GetForegroundControl().Name or ""
        if re.search(
            "powershell|terminal|command prompt|windows security|credential|registry editor|^run$|glidecue",
            title,
            re.I,
        ):
            raise Problem("Protected foreground application.")
        try:
            element = (
                self.ui.ControlFromPoint(*frame.point(a))
                if a.kind in ("click", "scroll up", "scroll down")
                else self.ui.GetFocusedControl()
            )
            if element.IsPassword:
                raise Problem("Protected input field.")
            role = element.ControlTypeName
            name = element.Name or ""
        except Problem:
            raise
        except Exception:
            if a.kind in ("key", "type"):
                raise Problem("Unable to verify focused control.") from None
            return ""
        if a.kind == "type" and role not in (
            "EditControl",
            "DocumentControl",
            "ComboBoxControl",
        ):
            raise Problem("Focus an editable field before typing.")
        if (
            a.kind == "click"
            and not name
            and role not in ("EditControl", "DocumentControl")
        ):
            return ""
        return f"{role} {name[:160]}"

    def verify(self, a, frame, control):
        if a.kind in ("wait", "launch"):
            return
        if self.control(a, frame) != control:
            raise Problem("Target control changed.")
        current = self.observe()
        if current.window != frame.window or current.image.size() != frame.image.size():
            raise Problem("Window changed before input.")
        if a.kind in ("click", "scroll up", "scroll down"):
            x, y = frame.point(a)
            area = QRect(x - 36, y - 19, 73, 39).intersected(frame.image.rect())
            if frame.image.copy(area) != current.image.copy(area):
                raise Problem("Target pixels changed. Run again.")
        if QGuiApplication.queryKeyboardModifiers() != Qt.NoModifier:
            raise Problem("Release modifier keys before running.")

    def perform(self, a, frame, checkpoint):
        x, y = frame.point(a)
        match a.kind:
            case "launch":
                system = Path(os.environ["SystemRoot"])
                if a.value == "browser":
                    os.startfile("https://www.google.com/")
                else:
                    exe = (
                        system / "System32/notepad.exe"
                        if a.value == "notes"
                        else system / "explorer.exe"
                    )
                    subprocess.Popen([str(exe)], shell=False)
                pause(1.6, self.stop)
            case "click":
                self.keys.click(x, y)
            case "scroll up" | "scroll down":
                self.keys.scroll(3 if a.kind == "scroll up" else -3, x, y)
            case "key":
                self.keys.hotkey(*a.value.split("+"))
            case "type":
                for char in a.value:
                    checkpoint()
                    if foreground() != frame.window:
                        raise Problem("Focus lost while typing.")
                    self.keys.write(char, interval=0.015, _pause=False)
            case "wait":
                pause(0.7, self.stop)
            case _:
                raise Problem("Unsupported input.")

    def settle(self):
        pause(0.65, self.stop)
