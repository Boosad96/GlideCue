# GlideCue 0.2.0 • test builds

- [Windows Python wheel](https://github.com/Boosad96/GlideCue/raw/refs/heads/main/downloads/glidecue-0.2.0-py3-none-any.whl) for Python 3.12
- [Android 11+ test APK](https://github.com/Boosad96/GlideCue/raw/refs/heads/main/downloads/GlideCue-preview.apk) signed by the [Android preview job](https://github.com/Boosad96/GlideCue/actions/runs/51343982980)
- [Installation steps and limitations](../releases/0.2.0.md)
- [File checksums](SHA256SUMS)

On Windows, compare the output of `Get-FileHash .\glidecue-0.2.0-py3-none-any.whl -Algorithm SHA256` with SHA256SUMS. The wheel is built with uv from the public Python sources. The Android APK is the unmodified test build from commit 3a0be22. The Android sources and shared brain have not changed since that job. The temporary Android certificate is for testing only.

The free client uses your own API key. Use a disposable desktop or test device. Read [SECURITY.md](../SECURITY.md) before starting. Check the resulting screen and keep the emergency stop available.
