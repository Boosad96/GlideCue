"""Provider-independent bounded observe / act loop."""

import json
import os
import re
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .planner import Problem, validate

RISK = re.compile(
    r"send|submit|publish|share|post\b|delete|discard|erase|remove|trash|empty bin|overwrite|replace|pay|buy|checkout|transfer|purchase|order\b|confirm|grant|allow|install|authorize|subscribe|checkout|place order|sign in|log in|upload|enviar|eliminar|pagar|supprimer|envoyer|senden|löschen|发送|删除|支付|भेज|हटा",
    re.I,
)
BLOCK = re.compile(
    r"powershell|command prompt|cmd\.exe|terminal\b|regedit|windows security|user account control|password|passcode|verification code|credit card|security code|api key|private key|seed phrase",
    re.I,
)


def guard(action, control):
    # Independent from model risk. Unknown controls are never silently clicked.
    if action.kind in ("wait", "done", "stop"):
        return False
    combined = " ".join([action.target, action.reason, control])
    if BLOCK.search(combined):
        raise Problem("Protected field or app. Finish manually.")
    if action.kind == "type":
        if not re.fullmatch(r"[ -~]{1,300}", action.value) or re.search(
            r"(?:file|javascript|data|ms-settings|shell|powershell):",
            action.value,
            re.I,
        ):
            raise Problem("Unsupported text or URI.")
    return (
        action.risk != "routine"
        or bool(RISK.search(combined))
        or (action.kind == "key" and action.value == "enter")
        or (action.kind == "click" and not control.strip())
    )


class Journal:
    def __init__(self, folder=None):
        root = (
            Path(folder or os.getenv("LOCALAPPDATA") or Path.home() / ".local/share")
            / "GlideCue"
            / "logs"
        )
        root.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.path = root / f"task-{time.time_ns()}.jsonl"

    def __call__(self, event, **fields):
        row = {"time": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
        fd = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "a", encoding="utf8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(goal, driver, decide, confirm, log, stop, limit=20, timeout=240):
    deadline = time.monotonic() + timeout
    history = []

    def checkpoint():
        if stop.is_set():
            raise Problem("Emergency stop.")
        if time.monotonic() >= deadline:
            raise Problem("Task timed out.")

    log("start", limit=limit, seconds=timeout)
    try:
        for index in range(1, limit + 1):
            checkpoint()
            frame = driver.observe()
            checkpoint()
            log("observe", step=index)
            action = validate(asdict(decide(goal, frame, history)))
            checkpoint()
            summary = action.summary()
            log(
                "decision",
                step=index,
                action=summary,
                risk=action.risk,
                reason=action.reason,
            )
            if action.kind in ("done", "stop"):
                log(action.kind, step=index)
                return action.kind, action.reason
            if (
                len(history) >= 2
                and summary == history[-1] == history[-2]
                and action.kind not in ("scroll up", "scroll down")
            ):
                raise Problem("Repeated action. Stopping to avoid a loop.")
            control = driver.control(action, frame)
            checkpoint()
            if guard(action, control):
                log("confirmation_requested", step=index)
                allowed = confirm(action, frame, control)
                log("approved" if allowed else "denied", step=index)
                if not allowed:
                    raise Problem("Action declined.")
            checkpoint()
            driver.verify(action, frame, control)
            checkpoint()
            log("dispatch", step=index, action=summary)
            driver.perform(action, frame, checkpoint)
            log("executed", step=index)
            history.append(summary)
            driver.settle()
        raise Problem("Step limit reached.")
    except Problem as exc:
        log("stopped", message=str(exc))
        raise
    except Exception as exc:
        log("error", error=type(exc).__name__)
        raise
