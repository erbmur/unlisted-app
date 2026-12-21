"""One scheduler process per campaign. The listener can only request inbox syncs."""
import os, ssl, threading, time
from pathlib import Path
import mode as b
import jobs
from mailbase import ACCOUNT

wake=threading.Event()
def listen():
    from imapclient import IMAPClient
    while True:
        (b.CONTROL/'listening').unlink(missing_ok=True)
        if not b.receiving():
            time.sleep(3)
            continue
        try:
            with IMAPClient("imap.gmail.com", ssl=True, ssl_context=ssl.create_default_context(),timeout=90) as box:
                box.login(ACCOUNT,Path('/run/gmail-key').read_text().strip())
                box.select_folder("INBOX",readonly=True)
                (b.CONTROL/'listener-error').unlink(missing_ok=True)
                wake.set()
                while b.receiving():
                    box.idle()
                    try:
                        until=time.monotonic()+1200
                        while b.receiving() and time.monotonic()<until:
                            (b.CONTROL/'listening').touch()
                            if any(len(event)>1 and event[1]==b'EXISTS' for event in box.idle_check(timeout=15)):
                                wake.set()
                                break
                    finally:
                        box.idle_done()
        except Exception as err:
            (b.CONTROL/'listener-error').touch()
            (b.CONTROL/'listening').unlink(missing_ok=True)
            print('IMAP reconnect in 60 seconds', type(err).__name__,flush=True)
            time.sleep(60)

def clean_loop():
    import housekeeping, subprocess, sys
    while True:
        jobs.house_wake.wait()
        jobs.house_wake.clear()
        try:
            if housekeeping.config()['enabled'] and housekeeping.allowed():
                # Upstream state locks are process-reentrant, not thread-local.
                subprocess.run([sys.executable,'housekeeping.py'],check=True,timeout=300,env={**os.environ,'HOUSE_ACCOUNT':ACCOUNT})
        except (Exception,SystemExit) as exc:
            print('Housekeeping deferred',type(exc).__name__,flush=True)


def slot(t):
    m=t.hour*60+t.minute
    return (t.date().isoformat(),m) if m-b.start() in (0,15,30) else None

def main():
    if not (b.CONTROL/'cutover').exists(): raise SystemExit('Cutover is locked')
    import mailbase
    global ACCOUNT
    ACCOUNT=mailbase.ACCOUNT=b.storage.load()['profile']['email']
    os.environ['FDB_SMTP_USER']=ACCOUNT
    if not ACCOUNT.endswith('@gmail.com') or not Path('/run/gmail-key').is_file():
        raise SystemExit('Configure the dedicated Gmail account first')
    import alerts, logging
    import local_ai
    threading.Thread(target=local_ai.loop,daemon=True).start()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    threading.Thread(target=alerts.loop,daemon=True).start()
    threading.Thread(target=clean_loop,daemon=True).start()
    threading.Thread(target=listen,daemon=True).start()
    previous=None
    reconcile=0
    decision_check=0
    import processing
    while True:
        if not (b.CONTROL/'cutover').exists(): return
        (b.CONTROL/'heartbeat').touch()
        if (b.CONTROL/'run').exists():
            import json
            path=b.CONTROL/'run'
            try:
                ticket=json.loads(path.read_text())
                path.unlink()
            except FileNotFoundError: continue
            if b.enabled(): jobs.work('manual',ticket)
            continue
        current=slot(b.now())
        if current and current!=previous and b.enabled():
            previous=current
            jobs.work('tick')
        elif (b.CONTROL/'sync').exists():
            (b.CONTROL/'sync').unlink(missing_ok=True)
            jobs.work('sync')
        elif b.receiving() and (wake.is_set() or time.monotonic()>=reconcile):
            wake.clear()
            reconcile=time.monotonic()+3600
            jobs.work('sync')
        if time.monotonic()>=decision_check:
            decision_check=time.monotonic()+15
            try:
                processing.consume()
            except (Exception,SystemExit) as exc:
                print('Decision check deferred',type(exc).__name__,flush=True)
        if b.receiving(): wake.wait(5)
        else: time.sleep(3)

if __name__=='__main__':
    main()
