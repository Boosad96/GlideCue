# Security and privacy

GlideCue sends input into the active session. Run this early preview on a disposable, single-display Windows desktop with test data. Use standard privileges. Stay present throughout. Do not run in a shell, banking app, password manager, administrator prompt or personal inbox.

## Trust and data

- Starting a task authorizes automatic input and repeated uploads of your visible screen, goal and recent step metadata until the task ends. Hide sensitive material, including notifications, before starting. The API key is supplied only to OpenAI. A Pro token is supplied to your configured HTTPS origin. Validate a hosted operator independently.
- Screenshots and voice recordings are processed in memory. Voice uses a separate upload after you select Stop and transcribe. Environment variables, OS memory, provider retention, proxy logs and crash reports have their own controls. The Responses request sets store=false.
- Local JSONL records cover observations, decisions, risk, approvals, attempted inputs, execution and final state. Typed values are redacted, but provider labels and explanations may contain sensitive screen content. The files are neither encrypted by the app nor tamperproof. Review or delete them under Action logs. Never share them unredacted.

## Limits

Screen instructions are untrusted. Local checks include an allowlist, model risk, visible accessible control labels, foreground stability, pixel rechecks around pointer targets, a step budget and emergency stop. F8 stops subsequent dispatch after the key is received. It cannot undo actions or cancel charges. A request already sent may complete. The mouse-corner PyAutoGUI failsafe remains enabled.

Controls can be mislabeled, hidden, localized or inaccessible. Screen content can mislead a model. Detection may miss harmful actions, including sends, deletes and payments. A field can auto-submit or change focus during typing. Avoid irreversible workflows. Approval should only be given when you independently understand what will happen.

Report privately through GitHub security advisories if enabled. Otherwise request a private contact channel without publishing vulnerability details. Rotate an exposed key immediately.
