import contextlib
import io
import socket
import tempfile
import unittest
from pathlib import Path
from pycapturehd import CaptureHD, ConnectionLost, NotReady, RecordingFormat, H264Profile, FileType
from pycapturehd.discovery import main as discover

def unused_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); return s.getsockname()[1]

class GuardTest(unittest.TestCase):
    def test_invalid_port_rejected_at_construction(self):
        for port in (0, 65536, '41794', 41794.0, True):
            with self.subTest(port=port), self.assertRaises(ValueError): CaptureHD('192.0.2.1', port=port)

    def test_malformed_host_reports_reason(self):
        with self.assertRaisesRegex(NotReady, 'idna'): CaptureHD('192.168..50', connect_timeout=1).connect()

    def test_interrupted_connect_stops_receiver(self):
        d = CaptureHD('127.0.0.1', port=unused_port(), connect_timeout=5)
        def interrupt(timeout=None): raise KeyboardInterrupt
        d._cv.wait = interrupt
        with self.assertRaises(KeyboardInterrupt): d.connect()
        self.assertFalse(d._worker.is_alive())

    def test_exit_does_not_mask_body_exception(self):
        d = CaptureHD('192.0.2.1')
        def stuck(): raise ConnectionLost('Receiver did not shut down')
        d.close = stuck
        with self.assertLogs('pycapturehd.client', 'WARNING'):
            self.assertFalse(d.__exit__(ValueError, ValueError('body'), None))
        with self.assertRaises(ConnectionLost): d.__exit__(None, None, None)

    def test_readme_setting_names(self):
        d = CaptureHD('192.0.2.1'); sent = []
        d._analog = lambda name, join, value, **kw: sent.append((name, value))
        d.set_recording_format('720p60'); d.set_recording_format('1080p24')
        d.set_streaming_profile('base'); d.set_recording_file_type('mp4'); d.set_mode('stream')
        self.assertEqual(sent, [('recording_format', RecordingFormat.HD_720P60), ('recording_format', RecordingFormat.HD_1080P24),
                                ('streaming_profile', H264Profile.BASELINE), ('recording_file_type', FileType.MP4), ('mode', 1)])
        for name, value in (('recording_format', '1080p60'), ('mode', True), ('volume', 50), ('streaming_bitrate', 500)):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError): d.set_setting(name, value)

    def test_discovery_never_overwrites_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'existing.jsonl'; log.write_text('keep\n', encoding='utf-8')
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(discover(['192.0.2.1', '--log', str(log)]), 2)
            self.assertIn('already exists', err.getvalue())
            self.assertEqual(log.read_text(encoding='utf-8'), 'keep\n')
