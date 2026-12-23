# Security and privacy

This is an early desktop-control release. Use a non-administrator session with test data. Stay present for each action.

## What leaves the computer

- Offline commands use a local screenshot and do not call a provider. The client has no analytics or background microphone listener.
- The microphone starts only after you select it with a provider configured. Upload requires confirmation. The transcript goes into the command editor.
- An approved AI request sends the full visible desktop snapshot and the goal to the configured provider. Notifications, other apps and visible secrets can be included. Close or cover them first. Pro sends the data through the operator's service.
- The client does not intentionally save recordings, screenshots, keys or prompt history on disk. OS swap, crash reports and other software are outside its control. Environment variables remain subject to your system's access controls. The Responses request sets store=false. Provider retention policies still apply.
- Requests use HTTPS without following redirects. An operator you configure can see uploaded data and the Pro token. Verify the origin independently. Keep credentials out of issues, screenshots and source control.

## Limits of action approval

Screen content can mislead a model. Treat hints as untrusted. An explicit approval permits a left click, three wheel steps or a click plus literal single-line input. A click can send a message, grant permission or delete something. You are responsible for checking what is under the marker. The model cannot return scripts, arbitrary keys or typing instructions to the executor.

The client rechecks the pixels around the target. A matching image does not prove application identity. Focus can change before input or while typing, and a page can react to a single character. Do not use GlideCue with high-impact actions. Stop discards a pending API result but cannot recall data or cancel charges after transmission.

## Reporting

Use GitHub private vulnerability reporting under the repository Security tab if enabled. Otherwise open an issue requesting a private contact channel without disclosing the problem or any credentials. Include your version and OS in the private report. Rotate any exposed key at its provider immediately.
