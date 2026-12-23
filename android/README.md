# Android agent preview

Personal test build for Android 11 or later. Use a spare device without sensitive accounts. This is an experimental AccessibilityService, distributed for sideload testing. It has no Play Store approval.

## Build

On Linux with JDK 17, zip, Android SDK platform 35 and build-tools 35.0.0, set ANDROID_HOME. In the repository root run

```sh
bash android/build.sh
adb install android/build/GlideCue-preview.apk
```

The build uses an ephemeral test certificate. Updates signed with different keys require a fresh installation. Do not share signing keys. The Android preview GitHub Actions job also builds a short-lived test artifact.

## Use

1. Open the target app first. Return to GlideCue. Read the access disclosure before enabling the agent in Android accessibility settings. Leave disabled outside testing. Respect device restrictions.
2. Enter a personal OpenAI key, or enter a hosted HTTPS origin with a Pro token. Type the task or dictate it using the system recognition provider. Voice recognition can send audio to the provider configured on your phone.
3. Select Start task and confirm. Switch to one safe target app within six seconds. The agent pins itself to the first eligible foreground package. It sends screenshots, task and recent steps to the chosen provider and uses accessibility actions to click, replace an editable field or scroll. Keep the visible Stop button available.
4. Inspect detected sensitive actions before granting one-time approval. Press Stop at any time. The private action log is in the main activity. It can include screen labels. Disable the accessibility service when finished.

The Android client reads the same model, instructions and response schema from the desktop brain.json at build time. It deliberately rejects Windows launch and keyboard actions. Custom canvases, secure windows, multi-app flows and some keyboards may not expose usable nodes. Navigation across apps stops the task. An in-flight upload cannot be recalled. Detection of risky actions is imperfect. Never test on banking, messaging or sensitive accounts.
