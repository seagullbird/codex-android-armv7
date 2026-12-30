#!/usr/bin/env python3
"""Unauthenticated stdio initialize smoke test; no model or account call."""
import argparse
import json
import queue
import subprocess
import threading
import time
from pathlib import Path

def smoke(command, output, timeout=40):
    if not command:
        raise ValueError("missing server command")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = queue.Queue()
    with output.open("w", encoding="utf-8") as log, output.with_suffix(".stderr").open("w", encoding="utf-8") as err:
        p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8")
        assert p.stdout is not None and p.stdin is not None
        def read():
            try:
                for line in p.stdout:
                    lines.put(line)
            finally:
                lines.put(None)
        threading.Thread(target=read, daemon=True).start()
        def send(obj):
            log.write(json.dumps({"sent": obj}) + "\n")
            log.flush()
            p.stdin.write(json.dumps(obj) + "\n"); p.stdin.flush()
        try:
            send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "armv7-ci", "version": "0.1.0"}}})
            deadline = time.monotonic() + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("no initialize result")
                try:
                    line = lines.get(timeout=remaining)
                except queue.Empty:
                    raise TimeoutError("no initialize result") from None
                if line is None:
                    raise RuntimeError("server exited before initialize")
                item = json.loads(line)
                log.write(json.dumps({"received": item}) + "\n"); log.flush()
                if isinstance(item, dict) and item.get("id") == 1:
                    if "error" in item or not isinstance(item.get("result"), dict):
                        raise RuntimeError("initialize response was not a result object")
                    break
            send({"method": "initialized"})
            p.stdin.close()
            if p.wait(timeout=55) != 0:
                raise RuntimeError(f"server exited with status {p.returncode}")
            print("APP_SERVER_INITIALIZE_OK")
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    smoke(args.command[1:] if args.command[:1] == ["--"] else args.command, args.output)
