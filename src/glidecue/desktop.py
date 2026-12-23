"""Single-action dispatcher. No tools, commands or arbitrary key codes from providers."""

import os
import re
import sys
import time

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QGuiApplication, QImage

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


def pixels(step, image):
    if any(type(i) is not int or not 0 <= i <= 1000 for i in (step.x, step.y)):
        raise Problem("Select a target before continuing.")
    return round(step.x * (image.width() - 1) / 1000), round(
        step.y * (image.height() - 1) / 1000
    )


def check(step, before, after, age):
    if step.kind not in ("click", "scroll up", "scroll down", "type"):
        raise Problem("This step is read-only.")
    if step.kind == "type" and not re.fullmatch(r"[ -~]{1,120}", step.literal):
        raise Problem("Unsupported text.")
    if age > 60 or before.size() != after.size() or before.isNull():
        raise Problem("Preview expired or display changed. Capture again.")
    x, y = pixels(step, before)
    area = QRect(x - 80, y - 48, 161, 97).intersected(before.rect())
    if before.copy(area) != after.copy(area):
        raise Problem("The target changed. Capture again to check its position.")
    return x, y


def execute(step, before, started):
    after = capture()
    x, y = check(step, before, after, time.monotonic() - started)
    if QGuiApplication.queryKeyboardModifiers() != Qt.NoModifier:
        raise Problem("Release all modifier keys and try again.")
    if sys.platform.startswith("linux"):
        _x11(step, x, y)
    elif sys.platform in ("darwin", "win32"):
        from pynput import keyboard, mouse

        if sys.platform == "darwin":
            scale = QGuiApplication.primaryScreen().devicePixelRatio()
            x, y = round(x / scale), round(y / scale)
        pointer = mouse.Controller()
        pointer.position = (x, y)
        if step.kind.startswith("scroll"):
            pointer.scroll(0, 3 if step.kind == "scroll up" else -3)
        else:
            pointer.click(mouse.Button.left)
            if step.kind == "type":
                time.sleep(0.12)
                keyboard.Controller().type(step.literal)
    else:
        raise Problem("Unsupported desktop.")


def _x11(step, x, y):
    from Xlib import XK, X, display
    from Xlib.ext.xtest import fake_input

    connection = display.Display()
    try:
        # Resolve every character before moving the pointer. No layout modification.
        strokes = []
        shift = connection.keysym_to_keycode(XK.XK_Shift_L)
        if step.kind == "type":
            if connection.screen().root.query_pointer().mask & X.LockMask:
                raise Problem("Turn off Caps Lock and retry.")
            for ch in step.literal:
                code = connection.keysym_to_keycode(ord(ch))
                levels = [
                    i
                    for i in (0, 1)
                    if code and connection.keycode_to_keysym(code, i) == ord(ch)
                ]
                if not levels:
                    raise Problem("Character unavailable on this keyboard layout.")
                strokes.append((code, levels[0]))
        fake_input(connection, X.MotionNotify, x=x, y=y)
        button = {"scroll up": 4, "scroll down": 5}.get(step.kind, 1)
        for _ in range(1 if button == 1 else 3):
            fake_input(connection, X.ButtonPress, button)
            fake_input(connection, X.ButtonRelease, button)
        connection.sync()
        if strokes:
            time.sleep(0.12)
        for code, upper in strokes:
            if upper:
                fake_input(connection, X.KeyPress, shift)
            try:
                fake_input(connection, X.KeyPress, code)
                fake_input(connection, X.KeyRelease, code)
            finally:
                if upper:
                    fake_input(connection, X.KeyRelease, shift)
        connection.sync()
    finally:
        connection.close()
