"""Quiet read-only join discovery (mark, diff, status, quit)."""
import argparse
import json
import logging
import time
import threading
from pathlib import Path
from .client import CaptureHD
from .exceptions import CaptureHDError

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('host'); ap.add_argument('--log',type=Path,default=Path('capture_discovery.jsonl'))
    args=ap.parse_args()
    started=time.monotonic(); log_lock=threading.Lock()
    with args.log.open('x',encoding='utf-8') as out:
        def report(**event):
            with log_lock:
                out.write(json.dumps({'t':round(time.monotonic()-started,3),**event})+'\n'); out.flush()
        # Library is quiet by default. Record raw frame traces to the same file.
        class RawHandler(logging.Handler):
            def emit(self,record):
                report(event='wire',message=record.getMessage())
        handler=RawHandler(); logger=logging.getLogger('pycapturehd.client'); logger.addHandler(handler); logger.setLevel(logging.DEBUG)
        try:
            with CaptureHD(args.host) as d:
                baseline=d.snapshot
                print('Connected. Commands: mark LABEL, diff, status, quit')
                def flush():
                    events,dropped=d.drain_events()
                    for e in events: report(event='initial' if e.previous is None else 'change',captured_t=round(e.timestamp-started,3),generation=e.generation,type=e.kind,join=e.join,old=e.previous,value=e.value)
                    if dropped: report(event='dropped',count=dropped)
                while True:
                    flush()
                    try: cmd=input('capture> ').strip()
                    except (EOFError,KeyboardInterrupt): break
                    flush()
                    if cmd=='quit': break
                    if cmd.startswith('mark '):
                        baseline=d.snapshot; report(event='marker',label=cmd[5:],generation=baseline.generation); print('Marked')
                    elif cmd=='diff':
                        s=d.snapshot
                        if not s.fresh or s.generation!=baseline.generation: print('Snapshot stale or reconnected; mark again'); continue
                        for k in sorted(s.joins.keys()|baseline.joins.keys()):
                            a,b=baseline.joins.get(k),s.joins.get(k)
                            if a!=b: print(f'{k[0].upper()}{k[1]}: {a!r} -> {b!r}')
                    elif cmd=='status':
                        s=d.snapshot; print(f'Fresh={s.fresh} Mode={s.mode} Idle={s.idle} Recording={s.is_recording} Streaming={s.is_streaming} Joins={len(s.joins)}')
                    else: print('Commands: mark LABEL, diff, status, quit')
                flush()
        except CaptureHDError as exc: print(f'Connection error: {exc}'); return 1
        finally: logger.removeHandler(handler)
    print(f'Saved {args.log}'); return 0

if __name__=='__main__': raise SystemExit(main())
