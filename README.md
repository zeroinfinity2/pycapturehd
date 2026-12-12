# pycapturehd

Unofficial, experimental Python library for the Crestron CAPTURE-HD-PRO. Built from observed device traffic and physical/remote control tests. No GUI or RackIO dependency. The v0.1.0 baseline passed live tests on CAPTURE-HD-PRO hardware 0001, firmware 1.001.0019. v0.1.1 is the initial public alpha release candidate. See [compatibility and validation](docs/compatibility.md). Not affiliated with Crestron.

## Install locally

Python 3.10+ (offline test suite executed on 3.13). No runtime dependencies. Use a virtual environment and run from the extracted repository:

```sh
python3 -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -v
python examples/smoke_test.py 192.0.2.1  # replace with recorder address
```

Installation needs setuptools as a build dependency. `pip install --no-build-isolation -e .` works if setuptools >=77 is installed. Not yet published to PyPI. For GitHub release assets, install the downloaded wheel with `python -m pip install pycapturehd-0.1.1-py3-none-any.whl`.

## API

```python
from pycapturehd import CaptureHD, Mode, RecordingFormat

with CaptureHD('192.0.2.1') as device:  # substitute your device's LAN address
    print(device.snapshot.fresh, device.storage.free_mb)
    print(device.audio.content, device.stream_url)
    if device.snapshot.idle:
        device.set_mode(Mode.RECORD)
        device.set_recording_format(RecordingFormat.HD_720P60)
        device.set_video_input('hdmi')
        # device.record()  # explicit action; uncomment only if wanted
```

Configuration methods return `CommandResult` with `sent`, `elapsed` and immutable `snapshot`. `sent=False` means requested feedback was already present; no packet sent. The default result representation omits the full snapshot; use `result.snapshot` explicitly. Calls block until matching feedback (and where applicable settling time) or raise an exception. Feedback is not independent proof of signal quality, actual file integrity or an RTSP client receiving frames. For UI integrations, call these methods from your own worker/executor, not the UI thread. `close()` disconnects only; it does not stop capture. No network access at construction.

### Settings

`get_setting(name)` and `set_setting(name, value)` support the names in [join reference](docs/join_reference.md). Convenience methods include `set_mode`, `set_video_input`, `set_camera_input`, `set_audio_input`, `set_recording_format`, `set_recording_bitrate`, `set_recording_file_type`, `set_streaming_format`, `set_streaming_bitrate`, `set_streaming_profile`, `set_volume`. Audio readback is grouped as `device.audio.content` and `device.audio.speech`; use `device.set_setting('content_bass', -3)` to write, with external monitoring muted and master volume at zero. Read-only dataclasses avoid implicit I/O on property assignment.

Transport: `record()`, `pause()`, `resume()`, `stop()`, `start_stream()`, `stop_stream()`. Select the appropriate mode explicitly while idle. Stopping paused capture may briefly resume on this firmware. Streaming can change the recording format; re-read the format when returning to recording mode. Never issue overlapping commands from another client or physical controls during a write.

### Live feedback

The receiver maintains heartbeat and cached typed joins; properties do not issue requests. Inspect `snapshot.fresh` before using values; stale snapshots can retain old values and missing values are `None`. A successful reconnect creates a new generation and a fresh cache. `snapshot.get('a', 2149)` and `snapshot.get('s', 2149)` are distinct. `drain_events()` returns `(list_of_events, dropped_count)` from a bounded queue for one consumer; timestamps are monotonic, and generations identify reconnects. No callbacks yet; applications can dispatch events themselves. Auto-reconnect defaults to enabled, but commands are **never** retried. On timeout/disconnect during a write, `CommandUncertain` blocks further writes until the operator checks the device and explicitly calls `acknowledge_uncertain()` with fresh feedback. `NotReady` and `InvalidState` indicate that writes were not attempted. Do not blindly retry.

### Discovery

```sh
capturehd-discover 192.0.2.1 --log capture_discovery.jsonl
```

Commands: `mark LABEL`, change one physical setting, wait, `diff`, `status`, `quit`. No control writes. An existing log is not overwritten. Raw traffic is logged at debug level and join events are drained at prompts with capture timestamps. The queue reports dropped events; raw traffic may contain private device information, so review before publishing. No general raw write API: only reviewed controls are exposed.

## Safety and compatibility

CIP uses plaintext TCP 41794 with fixed IP ID 03; connect only to your own or authorized recorder on a trusted LAN, not the public internet. Close competing Crestron clients before testing. All configuration changes are idle-only. Audio processing writes require master volume raw zero; volume writes limited to 0% and approximately 5%. Mute external monitoring. Allowlist values are intentionally narrower than advertised device ranges. Some values have been physically discovered but not individually remote-tested; see join reference. Unknown PIP, output EQ, mute, metering, serial writes and remaining recording time semantics are not implemented. No general CIP, TLS, smart objects or fragmented serial support.

## Development

[Protocol notes](docs/protocol.md), [join reference](docs/join_reference.md), regression fixtures under `tests/fixtures` (private address, device time and timezone removed; captures are derived from earlier tests). Fixture comparison tests exercise raw packet encoding, TCP fragmentation and feedback. Mock connection tests exercise handshake, state guards and reconnect behavior. See [API reference](docs/api.md), [changelog](CHANGELOG.md), [compatibility notes](docs/compatibility.md) and [contribution guidance](CONTRIBUTING.md). MIT licensed; see [LICENSE](LICENSE) and [acknowledgments](NOTICE.md). The package implements the observed CIP subset without a runtime dependency on pycrestron-cip.
