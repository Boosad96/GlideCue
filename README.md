# GlideCue

**Ask by voice or text. Check the target. Approve one step.**

GlideCue is a Python desktop assistant for people who want to see where an assistant will click before letting it act. Use it offline to point, click, type or scroll. Connect your own OpenAI API key for visual guidance and short voice commands.

![GlideCue in offline mode, showing Guide me, Take action and quick commands](docs/glidecue.png)

## Start in a minute

Use a desktop session with Python 3.11 or newer, Git and [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.12 is the tested version. The first run downloads Qt and other dependencies.

```sh
git clone https://github.com/Boosad96/GlideCue.git
cd GlideCue
uv run --locked --no-dev glidecue
```

Alternatively, from the source directory, install with `python -m pip install .` in a virtual environment and run `python -m glidecue`. The pip path resolves dependencies independently of the uv lockfile.

**Try it without an account.** Open a blank document behind GlideCue. Leave **Guide me** on, enter `Point at 500, 500` and select **Preview step**. A marker appears at the center of a still image. Nothing is clicked. Next, select **Type text**, complete the command as `Type Hello GlideCue`, preview, select the empty document on the image, check the marker and choose **Approve type**.

| Command | What happens |
| --- | --- |
| `Point at 500, 500` | Mark the center. Both axes range from 0 to 1000. |
| `Click` | Pick a spot, then approve one left click. |
| `Scroll down` or `Scroll up` | Pick the region to scroll three wheel steps. |
| `Type Hello` | Click the selected field and type literal text, up to 120 printable ASCII characters. No Enter key. |
| `Where is the search field?` | With a provider configured, preview a screenshot for AI guidance. |

**Guide me** never injects input. Quick commands choose **Take action**. You can switch back to **Guide me** before previewing. Esc cancels an open dialog. After approval the action is immediate and cannot be recalled. A changed target area or a preview over 60 seconds old cancels execution. Animated content and a blinking caret can trigger this check.

## Desktop support

- **Linux** uses X11 and XTEST. The input path was tested on a virtual X11 display. Wayland is unsupported. If Qt reports a missing xcb library, install your distribution's Qt xcb runtime dependencies, including libxcb-cursor.
- **Windows and macOS** have experimental input adapters. Real-device verification is pending. On macOS the launching application may need Screen Recording, Accessibility and optionally Microphone permissions. On Windows use a normal, non-elevated desktop.
- Use one display. Test on a blank document first. Scaling, input focus, keyboard layout and OS permissions can change behavior. Never use this on a password prompt, shell, payment page or sensitive document.

## Optional AI and voice

Open **Settings** and enter your own OpenAI API key for this session, or supply `OPENAI_API_KEY` through your environment. API usage may incur separate charges. Select the microphone and press **Stop and transcribe** within 15 seconds. Edit the transcript before continuing. Timeout discards the recording.

For an AI request the client asks before sending one full-screen PNG scaled to at most 1440 pixels per side and your request. The [Responses API](https://developers.openai.com/api/docs/guides/structured-outputs) returns a single structured step using `gpt-5.4-mini`. Voice uses [file transcription](https://developers.openai.com/api/docs/guides/speech-to-text) with `gpt-transcribe`. Model access depends on your account. The model cannot supply text to the typing adapter. Review every suggestion.

**Hosted access** is optional. If your provider has issued a Pro token, enter the trusted HTTPS origin and token in Settings or set `GLIDECUE_URL` and `GLIDECUE_TOKEN`. This routes approved uploads through that service to OpenAI. No hosted plan is required for the free client. This repository includes no hosted service or bundled credentials.

## Development

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
uv build
```

The tests use an offscreen Qt display, mock API calls and simulated input. They do not click your desktop. See [security and privacy](SECURITY.md) before reporting issues. Reproducible bug reports with OS, display scaling and a nonsensitive example are especially useful.

GlideCue is an independent implementation inspired by the public [Skydive workflow](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows). It does not access ChatGPT sessions or private interfaces. It uses discrete snapshots and reviewed steps. Continuous listening and autonomous multi-step control are outside this release.

Free for personal and internal business use under the [GlideCue Client License](LICENSE). Source available. Third-party libraries keep their own licenses.
