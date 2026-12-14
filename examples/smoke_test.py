"""Read-only unless --test-mode is explicitly given. No capture starts/stops."""
import argparse
import time
from pycapturehd import CaptureHD, Mode

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('host'); ap.add_argument('--test-mode',action='store_true')
    a=ap.parse_args()
    with CaptureHD(a.host) as d:
        s=d.snapshot
        print('Connected:',s.fresh,'joins:',len(s.joins),'mode:',s.mode.name if s.mode is not None else None)
        print('Idle:',s.idle,'Status:',repr(s.status_message),'Timer:',s.elapsed_seconds)
        print('Storage:',s.storage,'Audio:',s.audio,'URL:',s.stream_url)
        # IntEnum prints as a bare number on Python 3.11+, so show the name when known.
        def label(v): return getattr(v,'name',v)
        print('Video input:',label(d.get_setting('video_input')))
        print('Streaming format:',label(d.get_setting('streaming_format')))
        d.drain_events()
        if a.test_mode:
            if not s.idle: raise SystemExit('Must be idle for mode test')
            target=Mode.STREAM if s.mode==Mode.RECORD else Mode.RECORD
            print('Switching mode:',target.name)
            print(d.set_mode(target).elapsed,'seconds')
            print('Restoring:',s.mode.name)
            print(d.set_mode(s.mode).elapsed,'seconds')
        print('Monitoring 10 seconds; optionally change a setting locally.')
        end=time.monotonic()+10
        while time.monotonic()<end:
            events,dropped=d.drain_events()
            for e in events: print(f'{e.kind.upper()}{e.join}: {e.previous!r} -> {e.value!r}')
            if dropped: print('Dropped events:',dropped)
            if not d.connected: raise SystemExit('Connection lost')
            time.sleep(.25)
        print('PASS: live connection and state feedback. No recording or streaming initiated.')
if __name__=='__main__': main()
