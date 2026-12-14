"""Quiet read-only join discovery (mark, diff, status, quit)."""
import argparse
import json
import logging
import sys
import time
import threading
from pathlib import Path
from .client import CaptureHD
from .exceptions import CaptureHDError

def main(argv=None):
    ap=argparse.ArgumentParser(prog='capturehd-discover',description=__doc__)
    ap.add_argument('host',help="recorder's IP address")
    ap.add_argument('--log',type=Path,default=None,
                    help='new log file to write (default: capture_discovery_YYYYMMDD-HHMMSS.jsonl); never overwritten')
    args=ap.parse_args(argv)
    path=args.log or Path(time.strftime('capture_discovery_%Y%m%d-%H%M%S.jsonl'))
    try: out=path.open('x',encoding='utf-8')
    except FileExistsError:
        print(f'{path} already exists; choose another --log name (existing logs are never overwritten).',file=sys.stderr); return 2
    except OSError as exc:
        print(f'Cannot create {path}: {exc.strerror or exc}',file=sys.stderr); return 2
    started=time.monotonic(); log_lock=threading.Lock()
    logger=logging.getLogger('pycapturehd.client'); old_level=logger.level
    with out:
        def report(**event):
            with log_lock:
                out.write(json.dumps({'t':round(time.monotonic()-started,3),**event})+'\n'); out.flush()
        # Library is quiet by default. Record raw frame traces to the same file.
        class RawHandler(logging.Handler):
            def emit(self,record):
                report(event='wire',message=record.getMessage())
        handler=RawHandler(); logger.addHandler(handler); logger.setLevel(logging.DEBUG)
        status=0
        try:
            print(f'Connecting to {args.host} (up to 20 seconds; Ctrl+C to cancel)...')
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
                        s=d.snapshot; mode=s.mode.name if s.mode is not None else None
                        print(f'Fresh={s.fresh} Mode={mode} Idle={s.idle} Recording={s.is_recording} Streaming={s.is_streaming} Joins={len(s.joins)}')
                    else: print('Commands: mark LABEL, diff, status, quit')
                flush()
        except CaptureHDError as exc: print(f'Connection error: {exc}',file=sys.stderr); status=1
        except KeyboardInterrupt: print('\nCancelled.',file=sys.stderr); status=130
        finally: logger.removeHandler(handler); logger.setLevel(old_level)
    print(f'Log saved to {path}'); return status

if __name__=='__main__': raise SystemExit(main())
