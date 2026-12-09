"""Run Drift's three local development services until interrupted."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]


def commands():
    venv = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = str(venv) if venv.is_file() else sys.executable
    uvicorn = [python, "-u", "-m", "uvicorn", "--host", "127.0.0.1", "--no-access-log"]
    vite = ROOT / "frontend/node_modules/vite/bin/vite.js"
    node = shutil.which("node")
    if not node or not vite.is_file():
        raise RuntimeError("Install Node.js and run npm ci in frontend first.")
    return [
        ("backend", ROOT / "backend", [*uvicorn, "--port", "8000", "app.main:app"]),
        ("demo", ROOT / "demo-api", [*uvicorn, "--port", "8001", "main:app"]),
        ("frontend", ROOT / "frontend", [node, str(vite), "--host", "127.0.0.1", "--port", "5173", "--strictPort"]),
    ]


def relay(name, stream):
    with stream:
        for line in stream:
            print(f"[{name}] {line.rstrip()}", flush=True)


def stop(process):
    if os.name == "nt":
        if process.poll() is None:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def main():
    children = []
    readers = []
    interrupted = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: interrupted.set())
    group = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
             else {"start_new_session": True})
    try:
        for name, cwd, command in commands():
            if interrupted.is_set():
                break
            process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace", **group)
            children.append((name, process))
            reader = threading.Thread(target=relay, args=(name, process.stdout), daemon=True)
            reader.start()
            readers.append(reader)
        while not interrupted.wait(0.1):
            for name, process in children:
                if process.poll() is not None:
                    print(f"[dev] {name} exited ({process.returncode}).", file=sys.stderr)
                    return process.returncode or 1
        return 0
    except (OSError, RuntimeError) as exc:
        print(f"[dev] {exc}", file=sys.stderr)
        return 1
    finally:
        for _, process in children:
            stop(process)
        for _, process in children:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for reader in readers:
            reader.join(timeout=1)


if __name__ == "__main__":
    raise SystemExit(main())
