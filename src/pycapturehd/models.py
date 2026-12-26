from dataclasses import dataclass
from enum import IntEnum
from types import MappingProxyType
from typing import Mapping

class Mode(IntEnum):
    RECORD = 0
    STREAM = 1
class VideoInput(IntEnum):
    AUTO = 0
    HDMI = 1
    VGA = 2
class CameraInput(IntEnum):
    AUTO = 0
    SDI = 1
    COMPOSITE = 2
class AudioInput(IntEnum):
    AUTO = 0
    HDMI = 1
    UNBALANCED = 2
    BALANCED = 3
class RecordingFormat(IntEnum):
    HD_720P60 = 0
    HD_1080P24 = 1
    HD_720P30 = 2
    HD_720P24 = 3
class StreamingFormat(IntEnum):
    HD_720P60 = 0
    HD_720P30 = 1
    HD_720P15 = 2
    HD_720P10 = 3
    HD_1080P30 = 4
    HD_1080P15 = 5
    HD_1080P10 = 6
class FileType(IntEnum):
    TS = 0
    MP4 = 1
class H264Profile(IntEnum):
    HIGH = 0
    MAIN = 1
    BASELINE = 2
    BASE = 2  # alias

def decode_db(raw: int) -> float:
    if type(raw) is not int or not 0 <= raw <= 65535:
        raise ValueError('Expected uint16')
    return (raw - 65536 if raw >= 32768 else raw) / 10

@dataclass(frozen=True)
class AudioChannel:
    compensation: float | None
    mix: float | None
    bass: float | None
    treble: float | None
    delay: float | None = None

@dataclass(frozen=True)
class AudioState:
    volume: float | None
    content: AudioChannel
    speech: AudioChannel

@dataclass(frozen=True)
class StorageState:
    total_mb: int | None
    used_mb: int | None
    free_mb: int | None

@dataclass(frozen=True)
class Snapshot:
    generation: int
    fresh: bool
    joins: Mapping[tuple[str, int], bool | int | str]

    @classmethod
    def create(cls, generation, fresh, joins):
        return cls(generation, fresh, MappingProxyType(dict(joins)))
    def get(self, kind, join):
        return self.joins.get((kind, join))
    def a(self, join): return self.get('a', join)
    def d(self, join): return self.get('d', join)
    def s(self, join): return self.get('s', join)
    @property
    def mode(self):
        return Mode(self.a(882)) if self.a(882) in (0, 1) else None
    @property
    def status_message(self): return self.s(365)
    @property
    def stream_url(self):
        # Preserve raw serial feedback in joins. Tolerate an escaped scheme
        # separator without rewriting any other URL content.
        value = self.s(2149)
        if isinstance(value, str) and value.startswith(r'rtsp\://'):
            return 'rtsp://' + value[len(r'rtsp\://'):]
        return value
    @property
    def elapsed_seconds(self): return self.a(104)
    @property
    def recording_idle(self):
        return self.d(101) is False and self.d(103) is False and self.d(104) is True and self.a(357) == 0
    @property
    def idle(self):
        return (self.fresh and self.mode is not None and self.recording_idle and all(self.d(j) is False for j in (112,113,114)) and self.stream_url == '' and isinstance(self.status_message,str) and self.status_message.strip().rstrip('.') in ('','Done','Capture Ready'))
    @property
    def is_recording(self):
        return self.fresh and self.mode == Mode.RECORD and self.a(357) == 2 and self.d(101) is True and self.d(103) is False and self.d(104) is False
    @property
    def is_paused(self):
        return self.fresh and self.mode == Mode.RECORD and self.a(357) == 2 and self.d(103) is True and self.d(104) is False
    @property
    def is_streaming(self):
        return (self.fresh and self.mode == Mode.STREAM and self.recording_idle and self.d(113) is True and isinstance(self.stream_url,str) and self.stream_url.startswith('rtsp://') and isinstance(self.status_message,str) and self.status_message.startswith('Streaming'))
    @property
    def audio(self):
        def db(j):
            value = self.a(j)
            return decode_db(value) if value is not None else None
        volume, delay = self.a(101), self.a(1128)
        return AudioState(None if volume is None else volume*100/65535,
            AudioChannel(db(1126),db(1129),db(1130),db(1131),None if delay is None else delay/10),
            AudioChannel(db(1132),db(1134),db(1135),db(1136)))
    @property
    def storage(self): return StorageState(self.a(1381),self.a(1382),self.a(1383))
