"""Thread-safe synchronous control API with a background CIP receiver."""
import logging
import math
import socket
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from . import protocol as p
from .models import Snapshot, Mode
from .joins import ENUMS, BITRATES, AUDIO, REQUIRED
from .exceptions import ConnectionLost, NotReady, InvalidState, CommandUncertain

log = logging.getLogger(__name__)

@dataclass(frozen=True)
class CommandResult:
    command: str
    sent: bool
    elapsed: float
    snapshot: Snapshot = field(repr=False)

@dataclass(frozen=True)
class Event:
    generation: int
    kind: str
    join: int
    value: bool | int | str
    previous: bool | int | str | None
    timestamp: float

class CaptureHD:
    """One client per recorder. Use only on a trusted network; CIP is plaintext."""
    def __init__(self, host: str, *, port: int = 41794, auto_reconnect: bool = True, connect_timeout: float = 20, command_timeout: float = 35):
        if not math.isfinite(connect_timeout) or not math.isfinite(command_timeout) or min(connect_timeout,command_timeout) <= 0:
            raise ValueError('Timeouts must be finite and positive')
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError('Port must be an integer from 1 to 65535')
        self.host, self.port = host, port
        self.auto_reconnect, self.connect_timeout, self.command_timeout = auto_reconnect, connect_timeout, command_timeout
        self._cv = threading.Condition(threading.RLock())
        self._lifecycle = threading.Lock()
        self._command_lock = threading.Lock()
        self._stop = threading.Event()
        self._worker = None
        self._sock = None
        self._joins = {}
        self._generation = 0
        self._ready = False
        self._hb = None
        self._last_rx = None
        self._events = deque(maxlen=4096)
        self._dropped = 0
        self._uncertain = False
        self._error = None

    def __enter__(self):
        self.connect()
        return self
    def __exit__(self, exc_type, exc, tb):
        try: self.close()
        except ConnectionLost:
            if exc_type is None: raise
            # Do not mask the exception raised inside the with-block.
            log.warning('Receiver did not shut down while handling %s', exc_type.__name__)

    def connect(self):
        """Start receiver and wait for required initial joins and a heartbeat."""
        with self._lifecycle:
            started = False
            try:
                with self._cv:
                    if not self._worker or not self._worker.is_alive():
                        self._stop.clear()
                        self._error = None
                        self._worker = threading.Thread(target=self._run, name='capturehd-receiver', daemon=True)
                        self._worker.start(); started = True
                    deadline = time.monotonic() + self.connect_timeout
                    while not self._fresh():
                        remaining = deadline-time.monotonic()
                        if remaining <= 0 or not self._worker.is_alive() or self._stop.is_set():
                            break
                        self._cv.wait(min(remaining, .25))
                    if self._fresh(): return self
                    error = self._error
            except BaseException:
                # Interrupted (e.g. Ctrl+C): do not leave a receiver we started reconnecting in the background.
                if started: self._close_worker()
                raise
            self._close_worker()
            raise NotReady(f'No initial snapshot and heartbeat from {self.host}: {error or "timeout"}')

    def _close_worker(self):
        self._stop.set()
        with self._cv:
            self._ready = False
            self._cv.notify_all()
        worker = self._worker
        if worker and worker is not threading.current_thread():
            worker.join(timeout=6)
            if worker.is_alive():
                with self._cv:
                    if self._sock:
                        try: self._sock.shutdown(socket.SHUT_RDWR)
                        except OSError: pass
                worker.join(timeout=2)
            if worker.is_alive(): raise ConnectionLost('Receiver did not shut down')

    def close(self):
        """Disconnect only; does not stop a recording or stream."""
        with self._lifecycle: self._close_worker()

    def _fresh(self):
        now = time.monotonic()
        return bool(self._ready and not self._stop.is_set() and self._hb is not None and self._last_rx is not None and now-self._hb <= 12 and now-self._last_rx <= 12)
    @property
    def snapshot(self):
        with self._cv: return Snapshot.create(self._generation,self._fresh(),self._joins)
    @property
    def connected(self): return self.snapshot.fresh
    @property
    def audio(self): return self.snapshot.audio
    @property
    def storage(self): return self.snapshot.storage
    @property
    def stream_url(self): return self.snapshot.stream_url
    @property
    def status_message(self): return self.snapshot.status_message
    @property
    def elapsed_seconds(self): return self.snapshot.elapsed_seconds
    @property
    def is_recording(self): return self.snapshot.is_recording
    @property
    def is_paused(self): return self.snapshot.is_paused
    @property
    def is_streaming(self): return self.snapshot.is_streaming
    @property
    def last_received(self):
        """time.monotonic() of the last bytes received on this connection, or None.

        Any bytes count, heartbeat replies included: a sign of traffic, not a confirmed state."""
        with self._cv: return self._last_rx
    @property
    def uncertain(self):
        with self._cv: return self._uncertain
    def acknowledge_uncertain(self):
        """Only after an operator verifies physical state; never retries a command."""
        with self._command_lock, self._cv:
            if not self._fresh(): raise NotReady('Need fresh device feedback')
            self._uncertain = False
    def drain_events(self):
        """Return (events, dropped_count). Single consumer; no callbacks on receiver thread."""
        with self._cv:
            result = (list(self._events), self._dropped)
            self._events.clear(); self._dropped = 0
            return result

    def _send(self, data):
        # Caller holds _cv. This serializes heartbeat and application writes.
        if self._sock is None: raise ConnectionLost('Socket unavailable')
        log.debug('TX %s', data.hex())
        self._sock.sendall(data)

    def _run(self):
        while not self._stop.is_set():
            try:
                self._session()
            except (OSError, UnicodeError, ConnectionLost) as exc:  # UnicodeError: malformed host name
                with self._cv: self._error = str(exc)
                log.debug('Session ended: %s', exc)
            finally:
                with self._cv:
                    self._ready = False; self._sock = None; self._last_rx = None
                    self._cv.notify_all()
            if not self.auto_reconnect: return
            if self._stop.wait(2): return

    def _session(self):
        with socket.create_connection((self.host,self.port), timeout=5) as sock:
            sock.settimeout(.25)
            with self._cv:
                self._sock = sock; self._generation += 1; self._joins.clear()
                self._ready = False; self._hb = None; self._last_rx = None
                self._cv.notify_all()
            decoder = p.FrameDecoder(); stage = 'greeting'; start = time.monotonic()
            next_hb = float('inf'); query_at = None
            try:
                while not self._stop.is_set():
                    now = time.monotonic()
                    with self._cv:
                        if not self._ready and now-start > 15:
                            missing = sorted(REQUIRED-self._joins.keys()) if self._joins else []
                            raise ConnectionLost('Handshake or snapshot timeout' + (f'; recorder never reported {", ".join(f"{k.upper()}{j}" for k,j in missing)}' if missing else ''))
                        if self._ready and not self._fresh(): raise ConnectionLost('Heartbeat or receive timeout')
                        if now >= next_hb:
                            self._send(p.HEARTBEAT); next_hb = now+5
                        if stage == 'listening' and query_at is not None and now-query_at >= 3 and self._hb is not None and REQUIRED <= self._joins.keys():
                            self._ready = True; self._cv.notify_all()
                    try: data = sock.recv(8192)
                    except socket.timeout: continue
                    if not data: raise ConnectionLost('Peer closed connection')
                    with self._cv:
                        self._last_rx = time.monotonic()
                        for kind,payload in decoder.feed(data):
                            log.debug('RX %02x %s',kind,payload.hex())
                            if kind == 3: raise ConnectionLost('Device requested disconnect')
                            if stage == 'greeting' and kind == 15:
                                if payload != b'\x02': raise ConnectionLost('Unexpected recorder greeting')
                                self._send(p.REGISTER); stage = 'registering'
                            elif stage == 'registering' and kind == 2:
                                if payload != bytes.fromhex('ffff0003'): raise ConnectionLost('Registration rejected or unsupported response')
                                self._send(p.QUERY); stage = 'listening'; query_at = time.monotonic(); next_hb = query_at+5
                            elif stage == 'listening':
                                if kind == 13: self._send(p.HEARTBEAT_REPLY)
                                elif kind == 14 and payload == b'\x00\x00': self._hb = time.monotonic()
                                else:
                                    update = p.decode_join(kind,payload)
                                    if update:
                                        key = (update.kind,update.join); old = self._joins.get(key)
                                        if key not in self._joins or old != update.value:
                                            self._joins[key] = update.value
                                            if len(self._events) == self._events.maxlen: self._dropped += 1
                                            self._events.append(Event(self._generation,update.kind,update.join,update.value,old,time.monotonic()))
                        self._cv.notify_all()
            finally:
                with self._cv:
                    self._ready = False
                    if stage == 'listening':
                        try: self._send(p.DISCONNECT)
                        except (OSError,ConnectionLost): pass
                    self._cv.notify_all()

    def _command(self, name, allowed, done, packets, *, settle=0):
        with self._command_lock, self._cv:
            if not self._fresh(): raise NotReady('No fresh device snapshot')
            if self._uncertain: raise CommandUncertain('Previous write outcome uncertain; inspect device, then acknowledge_uncertain()')
            initial = self.snapshot
            if not allowed(initial): raise InvalidState(f'{name}: recorder not in required state')
            if done(initial): return CommandResult(name,False,0,initial)
            started = time.monotonic(); generation = self._generation
            try:
                if len(packets)==2:
                    self._send(packets[0])
                    try: time.sleep(.15)
                    finally: self._send(packets[1])
                else:
                    self._send(packets[0])
                deadline = started + self.command_timeout; matched = None
                while True:
                    state = self.snapshot; now = time.monotonic()
                    if generation != state.generation or not state.fresh:
                        raise CommandUncertain(f'{name}: connection lost after transmission')
                    if done(state):
                        if matched is None: matched = now
                        if now-matched >= settle: return CommandResult(name,True,now-started,state)
                    else: matched = None
                    if now >= deadline: raise CommandUncertain(f'{name}: feedback timeout; no retry')
                    self._cv.wait(min(.2,deadline-now))
            except BaseException as exc:
                self._uncertain = True
                if isinstance(exc,(OSError,ConnectionLost)): raise CommandUncertain(f'{name}: transmission outcome unknown') from exc
                raise

    def _analog(self, name, join, value, *, audio=False, settle=0):
        def allowed(s): return s.idle and s.a(join) is not None and (not audio or join == 101 or s.a(101)==0)
        return self._command(name,allowed,lambda s: allowed(s) and s.a(join)==value,[p.analog_packet(join,value)],settle=settle)

    def get_setting(self, name):
        """Known setting in human units; raw joins remain available in snapshot."""
        s = self.snapshot
        if name in ENUMS:
            join,enum = ENUMS[name]; value = s.a(join)
            if value is None: return None
            return enum(value) if value in enum._value2member_map_ else value
        if name in BITRATES: return s.a(BITRATES[name][0])
        if name in AUDIO:
            from .models import decode_db
            raw = s.a(AUDIO[name][0]); return None if raw is None else raw/10 if name=='content_delay' else decode_db(raw)
        if name=='volume': return s.audio.volume
        raise ValueError(f'Unknown setting {name!r}')

    def set_setting(self, name, value):
        """Write a tested configuration value. Unknown values are intentionally rejected."""
        if name in ENUMS:
            join,enum = ENUMS[name]
            if isinstance(value,str):
                key = value.strip().upper().replace('-','_')
                if key and key[0].isdigit(): key = 'HD_'+key
                try: value=enum[key]
                except KeyError: raise ValueError(f'Invalid {name}: {value!r}') from None
            if type(value) is not int and not isinstance(value,enum): raise ValueError(f'Invalid {name}: {value!r}')
            return self._analog(name,join,int(enum(value)),settle=1)
        if name in BITRATES:
            join,options=BITRATES[name]
            if type(value) is not int or value not in options: raise ValueError(f'{name}: tested values {sorted(options)}')
            return self._analog(name,join,value,settle=6)
        if name in AUDIO:
            join,options=AUDIO[name]
            if type(value) not in (int,float) or value not in options: raise ValueError(f'{name}: tested values {sorted(options)}')
            return self._analog(name,join,round(value*10)&0xffff,audio=True,settle=3)
        if name=='volume':
            if type(value) not in (int,float) or value not in (0,5): raise ValueError('Only 0 and 5 percent are enabled in v0.1; mute external monitoring')
            return self._analog(name,101,{0:0,5:3291}[value],audio=True,settle=3)
        raise ValueError(f'Unknown setting {name!r}')

    def set_mode(self,value): return self.set_setting('mode',value)
    def set_video_input(self,value): return self.set_setting('video_input',value)
    def set_camera_input(self,value): return self.set_setting('camera_input',value)
    def set_audio_input(self,value): return self.set_setting('audio_input',value)
    def set_recording_format(self,value): return self.set_setting('recording_format',value)
    def set_recording_bitrate(self,value): return self.set_setting('recording_bitrate',value)
    def set_recording_file_type(self,value): return self.set_setting('recording_file_type',value)
    def set_streaming_format(self,value): return self.set_setting('streaming_format',value)
    def set_streaming_bitrate(self,value): return self.set_setting('streaming_bitrate',value)
    def set_streaming_profile(self,value): return self.set_setting('streaming_profile',value)
    def set_volume(self,value): return self.set_setting('volume',value)
    def _pulse(self,name,join,allowed,done):
        return self._command(name,allowed,done,[p.digital_packet(join,True),p.digital_packet(join,False)])
    def record(self): return self._pulse('record',101,lambda s:s.mode==Mode.RECORD and (s.idle or s.is_recording),lambda s:s.is_recording)
    def pause(self): return self._pulse('pause',103,lambda s:s.is_recording or s.is_paused,lambda s:s.is_paused)
    def resume(self): return self._pulse('resume',101,lambda s:s.is_paused or s.is_recording,lambda s:s.is_recording)
    def stop(self): return self._pulse('stop',104,lambda s:s.mode==Mode.RECORD and (s.is_recording or s.is_paused or s.idle),lambda s:s.idle)
    def start_stream(self): return self._pulse('start_stream',112,lambda s:s.mode==Mode.STREAM and (s.idle or s.is_streaming),lambda s:s.is_streaming)
    def stop_stream(self): return self._pulse('stop_stream',114,lambda s:s.mode==Mode.STREAM and (s.idle or s.is_streaming),lambda s:s.idle)
