import re
import unittest
from pathlib import Path
from pycapturehd import CaptureHD, CommandResult, Snapshot, __version__
from pycapturehd import protocol as p

class ReleaseTest(unittest.TestCase):
    def test_command_repr_does_not_dump_snapshot(self):
        s = Snapshot.create(1, True, {('a', 881): 2})
        r = CommandResult('video_input', True, 0.5, s)
        self.assertEqual(repr(r), "CommandResult(command='video_input', sent=True, elapsed=0.5)")
        self.assertIs(r.snapshot, s)
        self.assertEqual(r.snapshot.a(881), 2)

    def test_stream_url_raw_and_public(self):
        for raw in ('rtsp://192.0.2.1/live.sdp', r'rtsp\://192.0.2.1/live.sdp'):
            with self.subTest(raw=raw):
                data = b'\x15\x08\x64\x03' + raw.encode()
                u = p.decode_join(5, b'\xff\xff' + bytes([len(data)]) + data)
                self.assertEqual(u.value, raw)
                s = Snapshot.create(1, True, {('s',2149):u.value, ('a',2149):6, ('a',882):1,
                    ('a',357):0, ('d',101):False, ('d',103):False, ('d',104):True,
                    ('d',113):True, ('s',365):'Streaming...'})
                self.assertEqual(s.s(2149), raw)
                self.assertEqual(s.stream_url, 'rtsp://192.0.2.1/live.sdp')
                self.assertTrue(s.is_streaming)
                self.assertEqual(s.a(2149), 6)
        for raw in ('', None, 'other'):
            self.assertEqual(Snapshot.create(1, True, {('s',2149):raw}).stream_url, raw)

    def test_version_matches_changelog(self):
        # The newest changelog heading must name the version being released; notes for the next one may stand above it.
        changelog = (Path(__file__).parent.parent / 'CHANGELOG.md').read_text(encoding='utf-8')
        newest = re.search(r'^## (?!Unreleased$)(\S+)', changelog, re.M).group(1)
        self.assertEqual(newest, __version__)
