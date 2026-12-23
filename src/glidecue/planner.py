"""Small, data-only boundary between the assistant and the desktop."""

import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path

import httpx

OPENAI = "https://api.openai.com/v1"


class Problem(Exception):
    """Messages suitable for display. Never embed upstream responses or keys."""


def clean(value, limit):
    return (
        isinstance(value, str)
        and 0 < len(value) <= limit
        and value.isprintable()
        and value.strip()
    )


def origin(url):
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", url):
        raise Problem("Enter a trusted HTTPS origin without a path.")
    return url


def post(url, key, **kwargs):
    if not re.fullmatch(r"[!-~]{8,512}", key):
        raise Problem("Set a valid key in Settings.")
    try:
        with httpx.Client(
            timeout=35, follow_redirects=False, trust_env=False
        ) as client:
            response = client.post(
                url, headers={"Authorization": f"Bearer {key}"}, **kwargs
            )
            if response.status_code in (401, 403):
                raise Problem("Access declined. Check your key and plan.")
            if response.status_code == 429:
                raise Problem("Rate or usage limit reached. Please try later.")
            response.raise_for_status()
            return response.json()
    except (ValueError, httpx.HTTPError) as err:
        raise Problem(
            "Request failed. Check connectivity, service and model access."
        ) from err


def transcribe(key, wav, service=""):
    if service:
        data = post(origin(service) + "/voice", key, content=wav)
    else:
        data = post(
            OPENAI + "/audio/transcriptions",
            key,
            data={"model": "gpt-transcribe"},
            files={"file": ("command.wav", wav, "audio/wav")},
        )
    if not isinstance(data, dict) or not clean(data.get("text"), 500):
        raise Problem("No usable transcript. Try a shorter request.")
    return data["text"].strip()


BRAIN = json.loads(Path(__file__).with_name("brain.json").read_text(encoding="utf8"))
SCHEMA = BRAIN["schema"]
KEYS = {"enter", "tab", "escape", "f2", "ctrl+l"}
APPS = {"browser", "notes", "files"}


@dataclass(frozen=True)
class Action:
    kind: str
    x: int
    y: int
    value: str
    target: str
    reason: str
    risk: str

    def summary(self):
        return {
            "kind": self.kind,
            "x": self.x,
            "y": self.y,
            "target": self.target,
            "value": self.value
            if self.kind != "type"
            else f"[{len(self.value)} characters]",
        }


def validate(raw):
    if not isinstance(raw, dict) or set(raw) != set(SCHEMA["required"]):
        raise Problem("Unexpected action format.")
    for field in ("kind", "risk"):
        if raw[field] not in SCHEMA["properties"][field]["enum"]:
            raise Problem("Unknown action or risk.")
    if any(type(raw[k]) is not int or not 0 <= raw[k] <= 1000 for k in ("x", "y")):
        raise Problem("Invalid location.")
    if not clean(raw["reason"], 200) or not clean(raw["target"], 200):
        raise Problem("Missing or invalid action description.")
    action = Action(**raw)
    if not isinstance(action.value, str):
        raise Problem("Invalid action value.")
    match action.kind:
        case "type":
            valid = bool(clean(action.value, 300))
        case "key":
            valid = action.value in KEYS
        case "launch":
            valid = action.value in APPS
        case _:
            valid = action.value == ""
    if not valid:
        raise Problem("Blocked unsupported action value.")
    return action


def plan(key, goal, png, history, platform="windows", service=""):
    if not clean(goal, 500) or platform not in ("windows", "android"):
        raise Problem("Invalid task.")
    image = base64.b64encode(png).decode("ascii")
    context = {"goal": goal, "platform": platform, "history": history[-8:]}
    if service:
        return validate(
            post(origin(service) + "/step", key, json={**context, "image": image})
        )
    reply = post(
        OPENAI + "/responses",
        key,
        json={
            "model": BRAIN["model"],
            "store": False,
            "max_output_tokens": 850,
            "instructions": BRAIN["instructions"],
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(context)},
                        {
                            "type": "input_image",
                            "image_url": "data:image/png;base64," + image,
                        },
                    ],
                }
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "agent_step",
                    "strict": True,
                    "schema": SCHEMA,
                }
            },
        },
    )
    try:
        if reply["status"] != "completed":
            raise Problem("Incomplete provider result.")
        parts = [
            p["text"]
            for m in reply["output"]
            if m["type"] == "message"
            for p in m["content"]
            if p["type"] == "output_text"
        ]
        if len(parts) != 1:
            raise Problem("No single action returned.")
        return validate(json.loads(parts[0]))
    except (TypeError, KeyError, ValueError) as exc:
        raise Problem("Invalid provider response.") from exc
