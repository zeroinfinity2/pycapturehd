# Changelog

## 0.2.0 — 2026-12-25

- New read-only property `last_received`: the `time.monotonic()` of the last bytes received on the current connection, heartbeat replies included, or `None`.
- The README's recipes call `connect()` before `stop()` and `stop_stream()`, so a recording can be stopped after a short network drop.
- A connection that never completes now names the joins the recorder did not report.
- A malformed host name gives its real reason instead of a timeout.
- `H264Profile.BASE` is an alias of `BASELINE`.

## 0.1.2 — 2026-12-13

First release published to PyPI (`pip install pycapturehd`).

- Rewrite the README for retro gaming hobbyists: plain-language setup, copy-paste recipes for recording and for streaming into OBS or VLC, a settings table and troubleshooting guide. Developer detail moved to the API reference.
- `connect()` interrupted by Ctrl+C or another exception now shuts down the receiver it started, instead of leaving it reconnecting in the background.
- Leaving a `with CaptureHD(...)` block because of an exception no longer replaces that exception if the receiver is slow to shut down.
- `CaptureHD` rejects an invalid `port` immediately with `ValueError`.
- `capturehd-discover` writes a new timestamped log by default, reports an existing log file or Ctrl+C with a message instead of a traceback, restores the library's log level on exit and shows the mode by name.
- Smoke test prints enum settings by name (`AUTO`, `HD_1080P10`) instead of bare numbers.
- Version is defined once in `pycapturehd.__version__`; a test checks it against this changelog.
- CI covers Python 3.10, 3.13, 3.14 and 3.15 and checks the built package. Package metadata lists Python 3.14 and 3.15.
- No protocol, write allowlist or command retry changes.

## 0.1.1 — Public source snapshot (not published as a package)

- Compact command result representation; the full immutable snapshot remains accessible.
- Normalize a literal escaped RTSP scheme separator in the public URL accessor if encountered, while preserving raw serial feedback. Earlier hardware packet captures contained ordinary `rtsp://` URLs; escaping in pasted terminal output is not proof of a device or decoder defect.
- Clarify smoke test output when mode configuration was performed but no capture was started.
- Document observed recording-format side effects during streaming, hardware validation and compatibility limits.
- Add regression tests, release metadata, MIT license and acknowledgments, API reference and contribution guidance.
- No protocol write allowlist changes or automatic command retries.

## 0.1.0 — Internal development baseline

- Native CIP subset, transport and configuration commands, state snapshots, event queue, reconnection and read-only discovery CLI.
- Hardware acceptance on CAPTURE-HD-PRO firmware 1.001.0019: session and state, mode writes, record/pause/resume/stop, stream start/stop, local changes, network reconnect and discovery.
