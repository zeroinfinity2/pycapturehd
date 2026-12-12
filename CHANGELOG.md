# Changelog

## 0.1.1 — Initial public release candidate

- Compact command result representation; the full immutable snapshot remains accessible.
- Normalize a literal escaped RTSP scheme separator in the public URL accessor if encountered, while preserving raw serial feedback. Earlier hardware packet captures contained ordinary `rtsp://` URLs; escaping in pasted terminal output is not proof of a device or decoder defect.
- Clarify smoke test output when mode configuration was performed but no capture was started.
- Document observed recording-format side effects during streaming, hardware validation and compatibility limits.
- Add regression tests, release metadata, MIT license and acknowledgments, API reference and contribution guidance.
- No protocol write allowlist changes or automatic command retries.

## 0.1.0 — Internal development baseline

- Native CIP subset, transport and configuration commands, state snapshots, event queue, reconnection and read-only discovery CLI.
- Hardware acceptance on CAPTURE-HD-PRO firmware 1.001.0019: session and state, mode writes, record/pause/resume/stop, stream start/stop, local changes, network reconnect and discovery.
