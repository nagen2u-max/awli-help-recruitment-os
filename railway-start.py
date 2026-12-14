"""Synthetic staging only. Start both original processes and stop together."""
import os, time, subprocess, sys, signal, urllib.request
from app.deployment import configuration_errors
from app.db import engine
from sqlalchemy import text
errors=configuration_errors()
if errors:
    raise SystemExit("; ".join(errors))
for _ in range(120):
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1 FROM schema_migrations WHERE version=2"))
        break
    except Exception:
        time.sleep(2)
else:
    raise SystemExit("Database not ready")
subprocess.run([sys.executable,"-m","app.bootstrap","seed"],check=True)
children=[]
def stop(*args):
    for c in children:
        if c.poll() is None: c.terminate()
    for c in children:
        try: c.wait(timeout=10)
        except subprocess.TimeoutExpired: c.kill()
    sys.exit(0)
signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
try:
    children.append(subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000","--no-access-log"]))
    for _ in range(60):
        if children[0].poll() is not None: raise RuntimeError("API exited")
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/ready",timeout=2).close()
            break
        except Exception: time.sleep(1)
    else: raise RuntimeError("API not ready")
    children.append(subprocess.Popen(["node","server.js"],cwd="/app/web"))
    while all(c.poll() is None for c in children): time.sleep(1)
    raise RuntimeError("Application process exited")
finally:
    for c in children:
        if c.poll() is None: c.terminate()
