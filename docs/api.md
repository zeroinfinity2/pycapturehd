# Public API

```python
from pycapturehd import (
    CaptureHD, CommandResult, Event,
    Snapshot, AudioState, AudioChannel, StorageState,
    Mode, VideoInput, CameraInput, AudioInput, RecordingFormat, StreamingFormat, FileType, H264Profile,
    CaptureHDError, ConnectionLost, NotReady, InvalidState, CommandUncertain,
)
```

`pycapturehd.__version__` gives the installed version.

## Client lifecycle

`CaptureHD(host, *, port=41794, auto_reconnect=True, connect_timeout=20, command_timeout=35)` creates a disconnected client; construction performs no network access. `connect()` waits for required feedback and returns the client; `close()` disconnects without stopping capture. A context manager connects and closes automatically. All I/O commands are synchronous and block until matching feedback (plus settling time where applicable) or an exception; call them from your own worker thread or executor, not a GUI thread. Use one client per recorder.

The receiver thread maintains the heartbeat and a cache of typed joins; properties never issue requests. Auto-reconnect is enabled by default and rebuilds the cache in a new generation, but commands are never retried or replayed.

## State

| Property / method | Meaning |
|---|---|
| `connected`, `snapshot.fresh` | Current synchronized session is fresh |
| `last_received` | `time.monotonic()` of the last bytes received on this connection, or `None`; any bytes count, heartbeat replies included, so it shows traffic, not a confirmed state |
| `snapshot.generation` | Session counter (increments on connection) |
| `snapshot.joins` | Immutable typed join mapping, keyed by `(kind, number)` |
| `snapshot.get(kind, join)`, `.a(join)`, `.d(join)`, `.s(join)` | Raw value or None |
| `snapshot.mode`, `snapshot.idle` | Mode and confirmed idle state |
| `is_recording`, `is_paused`, `is_streaming` | Feedback-derived booleans |
| `status_message`, `elapsed_seconds`, `stream_url` | Device text, timer and normalized RTSP URL |
| `storage` | `StorageState(total_mb, used_mb, free_mb)` |
| `audio` | `AudioState(volume, content, speech)`; channels contain compensation, mix, bass, treble, delay |
| `get_setting(name)` | Known setting; enums where recognized, otherwise raw or human-unit value |
| `drain_events()` | `(events, dropped_count)` for one consumer; event has generation, kind, join, value, previous, timestamp |

Check freshness before using cached data: stale snapshots can retain old values, and missing values are `None`. State snapshots are point-in-time copies; retrieve a new snapshot for current data. Analog, digital and serial join numbers are separate namespaces, so `snapshot.get('a', 2149)` and `snapshot.get('s', 2149)` are distinct values. Audio state is read-only; use setters rather than assignment. The speech channel has no mapped delay. Timer can retain old values. The event queue is bounded (4096 events); check dropped count and resynchronize from a fresh snapshot if needed. Event timestamps are `time.monotonic()` values and generations identify reconnects. There are no callbacks; dispatch drained events yourself.

## Writes

`set_setting(name, value)` and convenience methods listed in the [join reference](join_reference.md) and README accept only the documented allowlist. Enums, integer enum values and supported string names are accepted for enum settings. Bitrate arguments are integer kbps; audio settings are dB or ms; master volume accepts 0 or 5 (approximate percent). Configuration requires idle feedback; mute external monitoring and set volume to zero before audio processing changes.

Transport: `record()`, `pause()`, `resume()`, `stop()`, `start_stream()`, `stop_stream()`. Set the appropriate mode explicitly while idle. Capture continues if the client disconnects. No automatic write retries. Stopping a paused capture may briefly resume it on firmware 1.001.0019. Streaming can change the recording format; re-read it after returning to RECORD mode (see [compatibility notes](compatibility.md)). Never issue overlapping commands from another client or the front panel during a write.

`CommandResult.command`, `.sent`, `.elapsed` (seconds including settling), `.snapshot` (confirmation-time feedback). `sent=False` indicates already matching state, so no packet was sent; it is not a failed write. The concise repr omits snapshot contents. Feedback is not independent proof of signal quality, file integrity or an RTSP client receiving frames.

## Errors

`CaptureHDError` base; `NotReady` (no fresh snapshot), `InvalidState` (write guard), `CommandUncertain` (write outcome not known or prior uncertainty), `ConnectionLost` (connection problem). Invalid arguments raise `ValueError`. Inspect the physical recorder after uncertainty; `acknowledge_uncertain()` with fresh state clears the write block, but does not replay anything. `uncertain` reports the block. `NotReady` and `InvalidState` mean no write was attempted. Avoid concurrent external control during writes, and do not blindly retry.

## Discovery tool

```sh
capturehd-discover 192.0.2.1 --log capture_discovery.jsonl
```

Read-only; it sends no control writes. Commands: `mark LABEL`, then change one setting physically, wait, `diff`, `status`, `quit`. Without `--log`, each run writes a new timestamped `capture_discovery_YYYYMMDD-HHMMSS.jsonl`; an existing log is never overwritten (the tool exits with a message instead). Raw traffic is logged at debug level, and join events are drained at each prompt with capture timestamps; dropped events are reported. Raw traffic may contain private device information, so review logs before sharing them. There is no general raw write API; only reviewed controls are exposed.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Regression fixtures under `tests/fixtures` are sanitized captures from earlier hardware tests (private address, device time and timezone removed). Fixture tests exercise raw packet encoding, TCP fragmentation and feedback decoding; mock-connection tests exercise the handshake, state guards and reconnect behavior. See [protocol notes](protocol.md) and [contribution guidance](../CONTRIBUTING.md).
