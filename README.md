# pycapturehd

**Record and stream your retro gameplay with a second-hand Crestron CAPTURE-HD-PRO, controlled from your own computer.**

The CAPTURE-HD-PRO is a capture box built for classrooms and meeting rooms. It takes an HDMI or VGA video signal, records it, and can stream it live over your network. Units often turn up second-hand once offices and schools retire them. Out of the box, though, it expects to be driven by Crestron's own control panels and touchscreens. pycapturehd lets you control it from your own computer instead.

> **Unofficial and experimental.** This is a hobby project. It is not made, endorsed or supported by Crestron. It has been tested on one recorder (CAPTURE-HD-PRO, firmware 1.001.0019). Other models and firmware versions may behave differently.

## What you can do

- See what the recorder is doing: recording, paused, streaming or idle, plus free storage space.
- Switch between **record** mode and **stream** mode.
- Pick the video input: HDMI, VGA or automatic.
- Choose recording quality (up to 720p at 60 fps, or 1080p at 24 fps) and file type (MP4 or TS).
- Start, pause, resume and stop a recording.
- Start and stop a live stream, and get the stream address to open in OBS or VLC.

## Good to know before you buy or start

- **This is a toolkit, not an app.** There are no buttons or windows. You run short Python scripts in a terminal. The recipes below are ready to copy and paste, and you only need to change one line.
- **Retro video signals haven't been tested.** The recorder decides which signals it accepts. Many older consoles (240p/480i over composite, S-Video or RGB) will probably need an upscaler or converter to HDMI or VGA first. If you find a setup that works, please share it in an issue.
- **This library doesn't copy recordings off the recorder.** It only controls the recorder and reads its status.
- **Starting and stopping take time.** Recording and streaming can take 10–15 seconds to start or stop. That's normal.
- **Closing your script doesn't stop the recorder.** If a script ends, crashes or loses the network while recording or streaming, the recorder carries on. Run a stop command or use the recorder's own buttons.

## Setup

1. **Connect the recorder to your home network** with an Ethernet cable, on the same network as your computer. Find its IP address in your router's list of connected devices. It will look something like `192.168.1.50`.
2. **Install Python 3.10 or newer** from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add python.exe to PATH"** in the installer.
3. **Install pycapturehd.** Open a terminal (on Windows, PowerShell or Command Prompt; on a Mac, the Terminal app) and run:

   ```sh
   python -m pip install pycapturehd
   ```

   On a Mac or Linux, use `python3` instead of `python`. To update later, run the same command with `--upgrade` added.

   If you see an **externally-managed-environment** error (common on Linux), create a private Python folder for it first, then install inside it:

   ```sh
   python3 -m venv ~/capturehd
   source ~/capturehd/bin/activate
   python -m pip install pycapturehd
   ```

   Run `source ~/capturehd/bin/activate` again in each new terminal before running your scripts.

4. **Check the connection.** Save this as `check.py`, change the address on the first line, then run `python check.py`:

   ```python
   RECORDER = "192.168.1.50"  # <- change to your recorder's address

   from pycapturehd import CaptureHD

   with CaptureHD(RECORDER) as recorder:
       print("Status:", recorder.status_message)
       print("Recording:", recorder.is_recording)
       print("Streaming:", recorder.is_streaming)
       print("Free space (MB):", recorder.storage.free_mb)
   ```

   Connecting can take up to 20 seconds. If you see the status printed, you're ready.

## Recipes

### Record a gaming session

```python
RECORDER = "192.168.1.50"  # <- change to your recorder's address

from pycapturehd import CaptureHD

with CaptureHD(RECORDER) as recorder:
    recorder.set_mode("record")
    recorder.set_video_input("hdmi")            # or "vga" or "auto"
    recorder.set_recording_format("720p60")     # or "1080p24", "720p30", "720p24"
    recorder.set_recording_file_type("mp4")     # or "ts"

    recorder.record()
    input("Recording! Press Enter to stop... ")
    recorder.connect()  # waits if the network dropped and is reconnecting
    recorder.stop()
    print("Saved. Free space (MB):", recorder.storage.free_mb)
```

To pause and resume during a session, use `recorder.pause()` and `recorder.resume()`.

### Stream to OBS (and on to Twitch or YouTube)

The recorder streams over your local network. Pull that stream into OBS, then broadcast from OBS as usual.

```python
RECORDER = "192.168.1.50"  # <- change to your recorder's address

from pycapturehd import CaptureHD

with CaptureHD(RECORDER) as recorder:
    recorder.set_mode("stream")
    recorder.set_video_input("hdmi")
    recorder.set_streaming_format("720p30")     # see the settings list below

    recorder.start_stream()
    print("Stream address:", recorder.stream_url)
    input("Streaming! Press Enter to stop... ")
    recorder.connect()  # waits if the network dropped and is reconnecting
    recorder.stop_stream()
```

Copy the `rtsp://...` address it prints, then do one of these:

- **OBS:** add a **Media Source**, untick **Local File**, and paste the address into **Input**.
- **VLC:** choose **Media → Open Network Stream** and paste the address.

The recorder reports this address when it starts streaming, but playback in OBS and VLC hasn't been checked with this version. Please report how it goes.

**Heads-up:** streaming can change the recording quality setting on the recorder. Set your recording format again before your next recording.

## Settings you can change

Settings can only be changed while the recorder is idle, so not while it's recording or streaming.

| Setting | Method | Choices |
|---|---|---|
| Mode | `set_mode` | `"record"`, `"stream"` |
| Video input | `set_video_input` | `"auto"`, `"hdmi"`, `"vga"` |
| Camera input | `set_camera_input` | `"auto"`, `"sdi"`, `"composite"` |
| Audio input | `set_audio_input` | `"auto"`, `"hdmi"`, `"unbalanced"`, `"balanced"` |
| Recording quality | `set_recording_format` | `"720p60"`, `"1080p24"`, `"720p30"`, `"720p24"` |
| Recording file type | `set_recording_file_type` | `"mp4"`, `"ts"` |
| Recording bitrate (kbps) | `set_recording_bitrate` | `500`, `2000`, `2500`, `6000` |
| Streaming quality | `set_streaming_format` | `"720p60"`, `"720p30"`, `"720p15"`, `"720p10"`, `"1080p30"`, `"1080p15"`, `"1080p10"` |
| Streaming bitrate (kbps) | `set_streaming_bitrate` | `1000`, `1500`, `6000` |
| Streaming profile | `set_streaming_profile` | `"high"`, `"main"`, `"baseline"` |

Higher bitrates mean better quality but bigger files and more network traffic. The choices are deliberately limited to values that have been tested on real hardware. The recorder may support more. Volume and audio processing adjustments are also available but tightly restricted. See the [settings reference](https://github.com/zeroinfinity2/pycapturehd/blob/main/docs/join_reference.md).

## When something goes wrong

| Message | What it means | What to do |
|---|---|---|
| `NotReady` | The recorder didn't answer in time. | Check the IP address, the cable and that the recorder is on. Close any other Crestron software or touchscreen connected to it, then try again. |
| `InvalidState` | The recorder wasn't in the right state, for example changing a setting while recording, or starting a stream in record mode. Nothing was sent. | Stop what's running, or switch mode first. |
| `CommandUncertain` | A command was sent but the recorder never confirmed it, often because the network dropped. | Look at the recorder itself to see what it's doing. Then call `recorder.acknowledge_uncertain()`, or start a new script, before trying again; until then every command is refused. pycapturehd never repeats a command automatically. |
| `ValueError` | That choice isn't on the supported list. | Check the spelling against the table above. |

## Play it safe

- **Keep it on your home network.** The recorder's control connection has no password or encryption. Never expose it to the internet.
- **One controller at a time.** Don't press the recorder's front-panel buttons or use other control software while a command is running.
- **Protect your ears.** Turn down speakers and headphones before changing any volume or audio setting.

## Help improve it

Tried it with a different firmware version, a non-PRO CAPTURE-HD or a particular console and scaler? Please [open an issue](https://github.com/zeroinfinity2/pycapturehd/issues) with your model, firmware and what happened. A read-only `capturehd-discover` tool is included for exploring what the recorder reports. Its logs may contain details about your network, so check them before sharing.

Developers will find the full [API reference](https://github.com/zeroinfinity2/pycapturehd/blob/main/docs/api.md), [protocol notes](https://github.com/zeroinfinity2/pycapturehd/blob/main/docs/protocol.md), [compatibility notes](https://github.com/zeroinfinity2/pycapturehd/blob/main/docs/compatibility.md), [changelog](https://github.com/zeroinfinity2/pycapturehd/blob/main/CHANGELOG.md) and [contribution guide](https://github.com/zeroinfinity2/pycapturehd/blob/main/CONTRIBUTING.md) on GitHub.

## License

MIT licensed. See [LICENSE](https://github.com/zeroinfinity2/pycapturehd/blob/main/LICENSE) and [acknowledgments](https://github.com/zeroinfinity2/pycapturehd/blob/main/NOTICE.md). Crestron, CAPTURE-HD and CAPTURE-HD-PRO are names of Crestron Electronics, Inc.; this project is independent and not affiliated with them.
