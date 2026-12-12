# CAPTURE-HD-PRO join map

Observed on firmware 1.001.0019. Values are raw analog integers unless described otherwise. All named control joins have prior remote write evidence, but not every accepted value was individually remote-tested. The v0.1 allowlist includes previously observed physical values for audio; values listed here are not complete hardware ranges.

| Setting | Join | Values |
|---|---|---|
| mode | A882 | 0 record, 1 stream |
| video_input | A881 | 0 auto, 1 HDMI, 2 VGA |
| camera_input | A869 | 0 auto, 1 SDI, 2 composite |
| audio_input | A1138 | 0 auto, 1 HDMI, 2 unbalanced, 3 balanced |
| recording_format | A613 | 0 720p60, 1 1080p24, 2 720p30, 3 720p24 |
| recording_bitrate | A614 | 500, 2000, 2500, 6000 kbps |
| recording_file_type | A616 | 0 TS, 1 MP4 |
| streaming_format | A2149 | 0 720p60, 1 720p30, 2 720p15, 3 720p10, 4 1080p30, 5 1080p15, 6 1080p10 |
| streaming_bitrate | A2150 | 1000, 1500, 6000 kbps (500 observed locally only) |
| streaming_profile | A2151 | 0 high, 1 main, 2 baseline |
| volume | A101 | 0% or ~5% (raw 3291); readback raw/65535*100 |
| content_compensation | A1126 | -5, 0, 5 dB |
| content_mix | A1129 | -40, -8, 0 dB |
| content_bass | A1130 | -3, 0, 3 dB |
| content_treble | A1131 | -3, 0, 3 dB |
| content_delay | A1128 | 0, 20, 40 ms |
| speech_compensation | A1132 | -10, -5, 0, 5 dB |
| speech_mix | A1134 | -80, -40, -8, 0 dB |
| speech_bass | A1135 | -3, 0, 3 dB |
| speech_treble | A1136 | -3, 0, 3 dB |

| Transport and readback | Join |
|---|---|
| record/resume pulse and recording feedback | D101 |
| pause pulse/feedback | D103 |
| stop recording pulse/stopped feedback | D104 |
| start stream pulse | D112 |
| stream active feedback | D113 |
| stop stream pulse | D114 |
| elapsed seconds (may retain value stopped) | A104 |
| recording lifecycle (0 idle, 1 preparing, 2 active/paused) | A357 |
| status text | S365 |
| RTSP URL | S2149 |
| storage total, used, free (device-reported MB) | A1381, A1382, A1383; matching serial text |

Provisional: A870 and A1125 effective input candidates; A872 related format candidate; A1139 follows A1126; A1384 varies inversely with bitrate, candidate remaining recording time (units unknown). No writes to these joins. Output EQ, mute, PIP, VU enable and serial writes not mapped.

## Configuration interaction

Recording format A613 may change during streaming. See [compatibility notes](compatibility.md) for the observed sequence and recommended readback. Serial S2149 is preserved verbatim in the raw snapshot; the public `stream_url` accessor tolerates an escaped `rtsp\://` prefix.
