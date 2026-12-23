import os
from time import monotonic

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from glidecue import desktop, planner
from glidecue.app import Window, make_app
from glidecue.planner import Problem, Step, local, validate
from glidecue.ui import Preview

RAW = {"kind": "click", "x": 250, "y": 750, "hint": "The menu is here."}


@pytest.mark.parametrize(
    "change",
    [
        {"x": True},
        {"x": -1},
        {"y": 1001},
        {"kind": "type"},
        {"kind": "hotkey"},
        {"hint": "x\nEnter"},
        {"hint": "\u202eabc"},
        {"extra": "unexpected"},
        {"x": 2.1},
    ],
)
def test_reject_malformed(change):
    with pytest.raises(Problem):
        validate(RAW | change)


def test_guide_cannot_execute():
    assert validate(RAW, True).kind == "point"
    assert local("click", True).kind == "point"
    assert local("type Hello", True).literal == ""
    assert local("scroll up at 50, 50", False).x == 50
    assert local("Where is mute?", False) is None
    for text in ("type hey\nworld", "type " + "a" * 121, "click at 1200, 300"):
        with pytest.raises(Problem):
            local(text, False)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com",
        "https://me@site.org",
        "https://x/path",
        "https://example.com?token=foo",
        "file:///tmp",
    ],
)
def test_service_origin(url):
    with pytest.raises(Problem):
        planner.origin(url)


def test_api_contract(monkeypatch):
    def response(url, key, json):
        assert url == "https://api.openai.com/v1/responses"
        assert json["store"] is False and json["text"]["format"]["strict"]
        return {
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {"type": "output_text", "text": planner.json.dumps(RAW)}
                    ],
                }
            ],
        }

    monkeypatch.setattr(planner, "post", response)
    assert planner.plan("test", "help", b"image", True).kind == "point"
    monkeypatch.setattr(planner, "post", lambda *a, **kw: {"status": "incomplete"})
    with pytest.raises(Problem):
        planner.plan("test", "help", b"image", False)


@pytest.fixture
def screen():
    image = QImage(1000, 600, QImage.Format_RGB32)
    image.fill(QColor("white"))
    return image


def test_changed_stale_and_out_of_bounds(screen):
    step = validate(RAW)
    changed = screen.copy()
    changed.setPixelColor(250, 449, QColor("red"))
    assert desktop.check(step, screen, screen, 1) == (250, 449)
    for action, after, age in [
        (step, changed, 2),
        (step, screen, 61),
        (step, screen.scaled(800, 600), 0),
        (local("click", False), screen, 1),
        (validate(RAW, True), screen, 1),
        (Step("type", 100, 100, "", "Hi\n"), screen, 0),
    ]:
        with pytest.raises(Problem):
            desktop.check(action, screen, after, age)


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or make_app()


@pytest.mark.parametrize("mode", ["approve", "cancel", "guide", "share-cancel"])
def test_review(app, screen, monkeypatch, mode):
    monkeypatch.setattr(desktop, "capture", lambda: screen)
    calls = []
    monkeypatch.setattr(desktop, "execute", lambda *args: calls.append(args))
    window = Window()
    window.show()
    errors = []

    def review():
        dialog = app.activeModalWidget()
        try:
            view = dialog.findChild(Preview)
            yes = next(
                b
                for b in dialog.findChildren(QPushButton)
                if b.objectName() == "primary"
            )
            if mode == "share-cancel":
                assert yes.text() == "Share this screen"
                dialog.reject()
                return
            assert not yes.isEnabled()
            QTest.mouseClick(view, Qt.LeftButton, pos=view.rect().center())
            assert yes.isEnabled()
            if mode == "cancel":
                QTest.keyClick(dialog, Qt.Key_Escape)
            else:
                yes.click()
        except Exception as exc:
            errors.append(exc)
            if dialog:
                dialog.reject()

    QTimer.singleShot(50, review)
    guide = mode == "guide"
    if mode == "share-cancel":
        window.preview("Find it", False, None, ("unused", ""))
    else:
        window.preview("Click", guide, local("Click", guide), None)
    QTest.qWait(450)
    assert not errors, errors
    assert len(calls) == int(mode == "approve")
    if calls:
        assert calls[0][0].kind == "click" and calls[0][2] <= monotonic()
    window.hide()
