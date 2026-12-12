# Public API (v0.1.1)

`from pycapturehd import CaptureHD, Mode, VideoInput, CameraInput, AudioInput, RecordingFormat, StreamingFormat, FileType, H264Profile`

## Client lifecycle

`CaptureHD(host, *, port=41794, auto_reconnect=True, connect_timeout=20, command_timeout=35)` creates a disconnected client. `connect()` waits for required feedback and returns the client; `close()` disconnects without stopping capture. A context manager connects and closes automatically. All I/O commands are synchronous; use a worker thread for GUI integration. Use one client per recorder.

## State

| Property / method | Meaning |
|---|---|
| `connected`, `snapshot.fresh` | Current synchronized session is fresh |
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

Check freshness before using cached data. State snapshots are point-in-time copies; retrieve a new snapshot for current data. Audio state is read-only; use setters rather than assignment. The speech channel has no mapped delay. Timer can retain old values. The queue is bounded (4096 events); check dropped count and resynchronize from a fresh snapshot if needed.

## Writes

`set_setting(name, value)` and convenience methods listed in the [join reference](join_reference.md) and README accept only the documented allowlist. Enums, integer enum values and supported string names are accepted for enum settings. Bitrate arguments are integer kbps; audio settings are dB or ms; master volume accepts 0 or 5 (approximate percent). Configuration requires idle feedback; mute external monitoring and set volume to zero before audio processing changes.

Transport: `record()`, `pause()`, `resume()`, `stop()`, `start_stream()`, `stop_stream()`. Set the appropriate mode first. Capture continues if the client disconnects. No automatic write retries.

`CommandResult.command`, `.sent`, `.elapsed` (seconds including settling), `.snapshot` (confirmation-time feedback). `sent=False` indicates already matching state, not a failed write. The concise repr omits snapshot contents.

## Errors

`CaptureHDError` base; `NotReady` (no fresh snapshot), `InvalidState` (write guard), `CommandUncertain` (write outcome not known or prior uncertainty), `ConnectionLost` (connection problem). Invalid arguments raise `ValueError`. Inspect the physical recorder after uncertainty; `acknowledge_uncertain()` with fresh state clears the write block, but does not replay anything. `uncertain` reports the block. Avoid concurrent external control during writes.
