import socket
import threading
import time
import unittest
from pycapturehd import CaptureHD, InvalidState, CommandUncertain
from pycapturehd import protocol as p
from test_protocol import rows,FIXTURES

def digital(join,value): return b'\xff\xff\x03\x00'+((join-1)|(0 if value else 0x8000)).to_bytes(2,'little')
def analog(join,value): return b'\xff\xff'+p.analog_packet(join,value)[5:]
def serial(join,text):
    body=b'\x15'+(join-1).to_bytes(2,'big')+b'\x03'+text.encode(); return b'\xff\xff'+bytes([len(body)])+body
# Settled feedback per button, from capture_transport_quiet.jsonl and capture_stream_command_test.jsonl.
FEEDBACK={
    101:[analog(357,2),digital(101,True),digital(103,False),digital(104,False),serial(365,'Recording...')],
    103:[digital(103,True),digital(101,False)],
    104:[analog(357,0),digital(101,False),digital(103,False),digital(104,True),serial(365,'Done')],
    112:[digital(113,True),serial(365,'Streaming...'),serial(2149,'rtsp://192.0.2.1/live.sdp')],
    114:[digital(113,False),serial(2149,''),serial(365,' ')]}

class MockRecorder:
    def __init__(self):
        self.server=socket.socket(); self.server.bind(('127.0.0.1',0)); self.server.listen(); self.server.settimeout(.2)
        self.port=self.server.getsockname()[1]; self.stop=threading.Event(); self.drop=threading.Event(); self.ignore=threading.Event(); self.writes=[]; self.pulses=[]; self.errors=[]
        self.thread=threading.Thread(target=self.run,daemon=True); self.thread.start()
    def frame(self,k,payload): return bytes([k])+len(payload).to_bytes(2,'big')+payload
    def run(self):
        while not self.stop.is_set():
            try: conn,_=self.server.accept()
            except socket.timeout: continue
            except OSError: return
            try:
                with conn:
                    conn.settimeout(.1); conn.sendall(self.frame(15,b'\x02')); decoder=p.FrameDecoder()
                    while not self.stop.is_set():
                        if self.drop.is_set(): self.drop.clear(); break
                        try: data=conn.recv(8192)
                        except socket.timeout: continue
                        if not data: break
                        for k,b in decoder.feed(data):
                            if k==1: conn.sendall(self.frame(2,bytes.fromhex('ffff0003')))
                            elif k==13: conn.sendall(p.HEARTBEAT_REPLY)
                            elif k==3: return
                            elif k==5 and b==p.QUERY[3:]:
                                fixture=rows(FIXTURES/'capture_audio_command_test.jsonl'); frames=[]
                                for x in fixture:
                                    if x['event']=='tx' and x['hex']==p.HEARTBEAT.hex(): break
                                    if x['event']=='rx' and x['kind']==5: frames.append(self.frame(5,bytes.fromhex(x['hex'])))
                                conn.sendall(b''.join(frames))
                            elif k==5 and b[3:4]==b'\x14':
                                self.writes.append(b)
                                if not self.ignore.is_set(): conn.sendall(self.frame(5,b'\xff\xff'+b[2:]))
                            elif k==5 and b[3:4]==b'\x27':
                                wire=int.from_bytes(b[4:6],'little'); join,pressed=(wire&0x7fff)+1,not wire&0x8000
                                self.pulses.append((join,pressed))
                                if pressed: conn.sendall(b''.join(self.frame(5,x) for x in FEEDBACK[join]))
            except OSError: pass
            except Exception as exc: self.errors.append(exc); return
    def close(self): self.stop.set(); self.server.close(); self.thread.join(2)

class ClientTest(unittest.TestCase):
    def test_transport_buttons(self):
        m=MockRecorder(); d=CaptureHD('127.0.0.1',port=m.port,connect_timeout=10,command_timeout=2)
        try:
            d.connect(); d.set_mode('record')
            self.assertTrue(d.record().snapshot.is_recording)
            self.assertTrue(d.pause().snapshot.is_paused)
            self.assertTrue(d.resume().snapshot.is_recording)
            self.assertTrue(d.stop().snapshot.idle)
            d.set_mode('stream')
            self.assertTrue(d.start_stream().snapshot.is_streaming)
            self.assertTrue(d.stop_stream().snapshot.idle)
        finally: d.close(); m.close()
        self.assertEqual(m.pulses,[(j,pressed) for j in (101,103,101,104,112,114) for pressed in (True,False)])
        self.assertFalse(m.errors)

    def test_connection_write_guard_and_reconnect(self):
        m=MockRecorder(); d=CaptureHD('127.0.0.1',port=m.port,connect_timeout=10,command_timeout=2)
        try:
            d.connect(); self.assertTrue(d.snapshot.idle); self.assertEqual(d.audio.volume,0)
            self.assertGreater(len(d.drain_events()[0]),100)
            r=d.set_video_input('vga'); self.assertTrue(r.sent); self.assertEqual(r.snapshot.a(881),2)
            self.assertFalse(d.set_video_input('vga').sent); self.assertEqual(len(m.writes),1)
            with self.assertRaises(ValueError): d.set_streaming_bitrate(500)
            with self.assertRaises(InvalidState): d.start_stream()
            m.ignore.set()
            with self.assertRaises(CommandUncertain): d.set_video_input('hdmi')
            with self.assertRaises(CommandUncertain): d.set_camera_input('auto')
            self.assertEqual(len(m.writes),2)
            g=d.snapshot.generation; m.drop.set(); deadline=time.monotonic()+12
            while time.monotonic()<deadline and not (d.connected and d.snapshot.generation>g): time.sleep(.1)
            self.assertTrue(d.connected); self.assertGreater(d.snapshot.generation,g); self.assertTrue(d.uncertain)
            self.assertEqual(len(m.writes),2)
            d.acknowledge_uncertain(); self.assertFalse(d.uncertain)
        finally: d.close(); m.close()
        self.assertFalse(d.connected); self.assertFalse(m.errors)

    def test_last_received_follows_the_connection(self):
        m=MockRecorder(); d=CaptureHD('127.0.0.1',port=m.port,connect_timeout=10,command_timeout=2)
        def wait(condition):
            deadline=time.monotonic()+12
            while time.monotonic()<deadline and not condition(): time.sleep(.02)
            self.assertTrue(condition())
        try:
            self.assertIsNone(d.last_received)
            start=time.monotonic(); d.connect(); first=d.last_received
            self.assertGreaterEqual(first,start); self.assertLessEqual(first,time.monotonic())
            time.sleep(.05); d.set_video_input('vga'); self.assertGreater(d.last_received,first)
            m.drop.set(); wait(lambda: d.last_received is None)
            wait(lambda: d.last_received is not None)
        finally: d.close(); m.close()
        self.assertIsNone(d.last_received); self.assertFalse(m.errors)
