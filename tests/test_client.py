import json
import threading
from dataclasses import asdict, replace

import pytest

from glidecue import engine, planner
from glidecue.planner import Action, Problem, validate

CLICK = Action("click", 250, 300, "", "Search field", "Focus search", "routine")
DONE = replace(CLICK, kind="done", reason="Results shown")


class Driver:
    def __init__(self):
        self.steps = []
        self.frames = 0
        self.name = "EditControl Search"

    def observe(self):
        self.frames += 1
        return self.frames

    def control(self, *args):
        return self.name

    def verify(self, *args):
        pass

    def perform(self, action, frame, checkpoint):
        self.steps.append(action)

    def settle(self):
        pass


def task(tmp_path, driver, steps, confirm=lambda *args: False, stop=None, **kwargs):
    sequence = iter(steps)
    return engine.run(
        "search",
        driver,
        lambda *args: next(sequence),
        confirm,
        engine.Journal(tmp_path),
        stop or threading.Event(),
        **kwargs,
    )


def test_automatic_loop_and_redacted_log(tmp_path):
    d = Driver()
    typing = replace(CLICK, kind="type", value="private text")
    assert task(tmp_path, d, [CLICK, typing, DONE])[0] == "done"
    assert d.steps == [CLICK, typing] and d.frames == 3
    contents = next(tmp_path.rglob("*.jsonl")).read_text()
    assert "private text" not in contents
    events = [json.loads(line)["event"] for line in contents.splitlines()]
    assert events.count("executed") == 2 and events[-1] == "done"


@pytest.mark.parametrize(
    "name",
    [
        "Send",
        "Delete",
        "Pay now",
        "Place order",
        "Submit",
        "Unknown payment",
        "",
        "Enviar",
        "删除",
        "Allow",
    ],
)
def test_native_label_blocks_bad_classification(tmp_path, name):
    d = Driver()
    d.name = name
    with pytest.raises(Problem, match="declined"):
        task(tmp_path, d, [CLICK])
    assert d.steps == []


@pytest.mark.parametrize(
    "action",
    [
        replace(CLICK, kind="key", value="enter"),
        replace(CLICK, risk="pay"),
        replace(CLICK, risk="send"),
        replace(CLICK, risk="delete"),
    ],
)
def test_one_use_approval(tmp_path, action):
    approvals = iter([True, False])
    d = Driver()
    with pytest.raises(Problem, match="declined"):
        task(tmp_path, d, [action, action], lambda *args: next(approvals))
    assert d.steps == [action]


@pytest.mark.parametrize(
    "change",
    [
        {"x": True},
        {"x": -1},
        {"y": 1001},
        {"kind": "shell"},
        {"kind": "key", "value": "ctrl+v"},
        {"kind": "launch", "value": "powershell"},
        {"kind": "type", "value": "Hello\nWorld"},
        {"reason": "x\u202eabc"},
        {"risk": "trust"},
        {"extra": "unexpected"},
    ],
)
def test_reject_malformed(change):
    with pytest.raises(Problem):
        validate(asdict(CLICK) | change)


def test_interrupt_during_approval(tmp_path):
    stop = threading.Event()
    d = Driver()
    with pytest.raises(Problem, match="Emergency"):
        task(
            tmp_path,
            d,
            [replace(CLICK, risk="send")],
            lambda *_: stop.set() or True,
            stop,
        )
    assert not d.steps


def test_limit_and_repeat(tmp_path):
    with pytest.raises(Problem, match="limit"):
        task(tmp_path, Driver(), [CLICK], limit=1)
    with pytest.raises(Problem, match="Repeated"):
        task(tmp_path, Driver(), [CLICK] * 3)


def test_provider_contract(monkeypatch):
    def post(url, key, **kw):
        data = kw["json"]
        assert data["store"] is False and data["text"]["format"]["strict"]
        return {
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {"type": "output_text", "text": json.dumps(asdict(CLICK))}
                    ],
                }
            ],
        }

    monkeypatch.setattr(planner, "post", post)
    assert planner.plan("dummy", "find search", b"png", []) == CLICK


def test_screen_protection():
    with pytest.raises(Problem):
        engine.guard(CLICK, "Password")
    with pytest.raises(Problem):
        engine.guard(replace(CLICK, kind="type", value="javascript:foo"), "EditControl")


def test_app():
    from glidecue.app import Window, make_app

    app = make_app()
    w = Window()
    w.show()
    app.processEvents()
    assert w.isVisible()
    w.hide()
