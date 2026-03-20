"""
Wrapper: runs root_cause_engine for 45 seconds, captures all stdout+stderr
to engine_test.log in UTF-8, then exits cleanly.
"""
import subprocess
import sys
import time
import os

log_path = os.path.join(os.path.dirname(__file__), "engine_test.log")

python = os.path.join(os.path.dirname(sys.executable), "python.exe")
if not os.path.exists(python):
    python = sys.executable

proc = subprocess.Popen(
    [python, "-m", "ml_engine.root_cause.root_cause_engine"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    encoding="utf-8",
    errors="replace",
    env={**os.environ, "PYTHONUNBUFFERED": "1"},
    cwd=os.path.dirname(__file__)
)

deadline = time.time() + 45  # run for 45 seconds

with open(log_path, "w", encoding="utf-8") as f:
    while time.time() < deadline:
        line = proc.stdout.readline()
        if line:
            print(line, end="")   # echo to terminal
            f.write(line)
            f.flush()

proc.terminate()
proc.wait()
print("\n[wrapper] Engine stopped. Results written to engine_test.log")
