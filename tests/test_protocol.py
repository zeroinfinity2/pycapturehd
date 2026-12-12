import json
import unittest
from pathlib import Path
from pycapturehd import protocol as p
from pycapturehd.models import decode_db, Snapshot
from pycapturehd.joins import REQUIRED

FIXTURES=Path(__file__).parent/'fixtures'
def rows(path): return [json.loads(l) for l in path.read_text().splitlines()]

class ReplayTest(unittest.TestCase):
    def test_all_recorded_feedback(self):
        for path in sorted(FIXTURES.glob('*.jsonl')):
            with self.subTest(path=path.name):
                data=rows(path); decoder=p.FrameDecoder(); actual=[]; seen={}
                wire=b''.join(bytes([x['kind']])+len(bytes.fromhex(x['hex'])).to_bytes(2,'big')+bytes.fromhex(x['hex']) for x in data if x['event']=='rx')
                for i in range(0,len(wire),17):
                    for kind,payload in decoder.feed(wire[i:i+17]):
                        u=p.decode_join(kind,payload)
                        if not u: continue
                        key=(u.kind,u.join)
                        if key not in seen or seen[key]!=u.value:
                            actual.append(('initial' if key not in seen else 'change',*key,u.value)); seen[key]=u.value
                expected=[(x['event'],x['type'],x['join'],x['value']) for x in data if x['event'] in ('initial','change')]
                self.assertEqual(actual,expected)
                self.assertEqual(decoder.buffer,b'')
                self.assertTrue(REQUIRED<=seen.keys())
    def test_recorded_write_encoding(self):
        for path in FIXTURES.glob('*.jsonl'):
            for x in rows(path):
                if x['event']!='tx': continue
                b=bytes.fromhex(x['hex'])
                if b.startswith(bytes.fromhex('05000800000514')):
                    self.assertEqual(p.analog_packet(int.from_bytes(b[7:9],'big')+1,int.from_bytes(b[9:11],'big')),b)
                elif b.startswith(bytes.fromhex('05000600000327')):
                    w=int.from_bytes(b[7:9],'little'); self.assertEqual(p.digital_packet((w&0x7fff)+1,not bool(w&0x8000)),b)
                else: self.assertIn(b,(p.REGISTER,p.QUERY,p.HEARTBEAT,p.DISCONNECT,p.HEARTBEAT_REPLY))
    def test_signed_and_typed_join(self):
        self.assertEqual(decode_db(65486),-5)
        self.assertEqual(decode_db(64736),-80)
        s=Snapshot.create(1,True,{('a',2149):6,('s',2149):'rtsp://192.0.2.1/live.sdp'})
        self.assertEqual(s.a(2149),6); self.assertTrue(s.stream_url.startswith('rtsp://'))
        with self.assertRaises(TypeError): s.joins[('a',1)]=3
    def test_invalid_packets(self):
        for join,value in [(0,1),(1,-1),(1,65536),(True,1)]:
            with self.assertRaises(ValueError): p.analog_packet(join,value)
        self.assertIsNone(p.decode_join(5,bytes.fromhex('ffff0415016401')))
