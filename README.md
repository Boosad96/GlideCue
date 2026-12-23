# GlideCue • Windows vision agent

Give a task by voice or text. GlideCue observes the desktop, asks a vision model for the next step, executes it with PyAutoGUI and looks again. **Routine steps run automatically.** Press **F8** from any window to stop.

![GlideCue desktop agent](docs/glidecue.png)

[Download the Windows wheel or Android APK](https://github.com/Boosad96/GlideCue/tree/main/downloads) · [Windows task evidence](https://github.com/Boosad96/GlideCue/actions/runs/51345042296/job/158625812116)

## Install on Windows

Use a normal, non-admin session with one display. Install [Python 3.12](https://www.python.org/downloads/) and Git. In PowerShell run

```powershell
git clone https://github.com/Boosad96/GlideCue.git
cd GlideCue
py -3.12 -m pip install uv
py -3.12 -m uv run --locked --no-dev glidecue
```

Alternatively install the downloaded source in a virtual environment with `python -m pip install .` and run `python -m glidecue`. Version 0.2 replaces the old guide interface.

1. In **Settings** provide your own OpenAI API key for this session. Alternatively set `OPENAI_API_KEY` before starting. Free client use has no subscription requirement. API usage is separately billed. Keep your API project budget low during testing.
2. Use a clean desktop. Try **Open Notepad and write a shopping list**. The microphone records up to 15 seconds. Select **Stop and transcribe** before timeout. Check the transcript and select **Run task**.
3. The start dialog authorizes repeated screenshots and automatic input for this task. Keep watching. The agent pauses on detected sends, deletes, payments, uncertain clicks and Enter. Verify the actual target. Press F8 to interrupt. See [limitations](SECURITY.md).
4. Review the result yourself. The agent stops on a model completion report, a safety stop, repeated steps, 20 steps or a four-minute budget checked between operations. In-flight network operations can finish later.

## How it works

- Qt captures the primary screen, scales a copy to a maximum edge of 1440 pixels and sends it with the goal and up to eight recent action summaries. The default model is `gpt-5.4-mini` using [structured responses](https://developers.openai.com/api/docs/guides/structured-outputs). Voice uses [file transcription](https://developers.openai.com/api/docs/guides/speech-to-text) with `gpt-transcribe`.
- The planner may click, type one printable ASCII line, scroll, wait, open a browser, Notepad or Explorer, or use a limited key set. It cannot supply shell commands to a process launcher, arbitrary application paths or arbitrary key chords. Only use US keyboard layout for this preview.
- Windows UI Automation inspects the focused control and click target. F8 uses a dedicated Windows message queue. Actions and decisions are logged to `%LOCALAPPDATA%\GlideCue\logs`. Typed values are replaced by lengths. Review the logs privately.
- **Optional hosted service** accepts an HTTPS origin and Pro token in Settings. Approved screen and voice data then go through that provider. No service secrets or billing code are distributed here. No commercial subscription is needed to bring your own key.

## Android

[Build and run the Android accessibility agent](android/README.md) on a spare Android 11+ device. It shares the Windows model and action schema. The Android adapter works in one app per task and has a visible Stop control.

## Tests and development

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
uv build
```

The unit suite simulates provider replies. The separate Windows input job uses a dedicated test window, synthetic instructions and a real F8 key event. Completion reports from a model are not independent proof of success.

The Windows task suite opens local browser pages, fills fields and searches test data, writes an email to a local outbox, renames a temporary file through a native test field and enters a note in Notepad. It uses scripted decisions and approvals, with no paid calls or external email delivery.

GlideCue is an independent implementation inspired by [Skydive](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows). No ChatGPT account session or private API is used. See the [source-available license](LICENSE) for free personal and internal business use.
