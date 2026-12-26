# Compatibility and validation

| Device | Hardware | Firmware | Status |
|---|---|---|---|
| Crestron CAPTURE-HD-PRO | 0001 | 1.001.0019 | v0.1.0 live-tested on macOS; v0.1.2 smoke test, mode switching and transport commands passed |
| CAPTURE-HD (non-PRO) | Unknown | Unknown | Not tested |
| Other firmware, hardware or Crestron devices | Unknown | Unknown | Not tested |

Python 3.10+ is the declared minimum. The offline test suite passed on Python 3.13 on macOS and on Python 3.11 and 3.15 on Windows; CI runs it on Linux, macOS and Windows with Python 3.10, 3.13, 3.14 and 3.15. Releases after v0.1.0 are small revisions of the hardware-tested baseline; rerun the smoke test against a recorder before publishing. Earlier standalone probes ran on Windows and macOS. Raspberry Pi/Linux hardware compatibility is expected but not demonstrated by a live recorder session.

## Hardware evidence

The v0.1.0 client synchronized 162 joins, switched RECORD/STREAM and back, completed record (15.52 s), pause (0.87 s), resume (1.19 s), stop (12.58 s), and stream start (10.06 s). Stream stop was confirmed in the final idle snapshot; its separate duration was not printed. RTSP URL feedback and active state were reported. Recorded media integrity and actual RTSP playback using this version were not independently checked. The network cable test invalidated the cache and then recovered 162 joins in generation 2. Local VGA/HDMI changes appeared in A881 and A870 and in discovery logs. Earlier scripts confirmed the configuration and audio join writes documented in the join map; not every setting was retested through the packaged library.

The v0.1.2 read-only smoke test (2026-12-13, without `--test-mode`) connected and synchronized 162 joins with the recorder idle in STREAM mode. Idle detection held with status text `' '` and an empty stream URL; A104 retained a stale timer value (13) while idle. Storage, audio readback (volume 0) and enum settings were reported, and the 10-second monitoring window stayed connected. No writes were sent in that run. A follow-up `--test-mode` run the same day switched STREAM to RECORD (confirmed in 1.54 s) and back to STREAM (2.01 s), with matching A882 feedback events. The maintainer also exercised the transport commands (record, pause, resume, stop, stream start/stop) on this recorder in a separate session; timings from that session are not recorded here. Recorded media integrity and RTSP playback remain unverified.

A read-only check of v0.2.0 (2026-12-25) synchronized 162 joins with the recorder idle in RECORD mode, and `last_received` followed the heartbeat replies, about every five seconds. Mode switching and transport were not repeated: their code is unchanged since v0.1.2.

## Device-side format coupling

During a stream-start/stop sequence with A2149=6 (1080p10), A613 changed from 3 (720p24) to 1 (1080p24), and A872 from 3 to 4. The new A613 value persisted after returning to RECORD. This is an observed device-side change, not a proven causal rule or complete compatibility matrix. Re-read recording settings after streaming or mode transitions and explicitly restore preferences while idle if necessary. The library does not automatically restore formats or infer constraints. A104 can retain the last elapsed timer when idle; do not use it alone to infer active capture.

## Limits

Plaintext TCP, fixed IP ID 03; use an authorized device on a trusted LAN. No TLS, general CIP support, unknown join writes, callbacks, metering, PIP, serial writes, playback or file verification. Configuration and audio restrictions remain in place. Feedback is not independent evidence of actual signal routing or encoded media quality.
