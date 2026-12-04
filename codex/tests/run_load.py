"""Run two k6 trials against a fresh local Uvicorn process and temporary database."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def wait_until_ready(base, server):
    for _ in range(100):
        if server.poll() is not None:
            raise RuntimeError("Uvicorn exited during startup.")
        try:
            with urlopen(f"{base}/ready", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(.2)
    raise RuntimeError("Readiness timed out.")


def run(k6, seconds, results):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    results.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="neurahack-load-") as temp:
        env = dict(os.environ, NEURAHACK_DB=str(Path(temp) / "load.sqlite3"))
        with (results / "server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                                       "--port", str(port), "--no-access-log"],
                                      cwd=ROOT, stdout=log, stderr=log, env=env)
            exit_codes = []
            try:
                wait_until_ready(base, server)
                for users in (10, 25):
                    args = [k6, "run", "--quiet", "--no-color",
                            "--summary-export", str(results / f"k6-{users}-vu.json"),
                            "-e", f"QUEUE_URL={base}/api/queue", "-e", f"VUS={users}",
                            "-e", f"DURATION={seconds}s", "-e", f"EXPECT_REPLAY={int(users == 25)}",
                            str(ROOT / "tests/queue.k6.js")]
                    with (results / f"k6-{users}-vu.log").open("w", encoding="utf-8") as report:
                        trial = subprocess.Popen(args, cwd=ROOT, stdout=report, stderr=report)
                        try:
                            if users == 25:
                                time.sleep(seconds / 3)
                                request = Request(f"{base}/api/replays", data=json.dumps({"scenarios": ["C"]}).encode(),
                                                  headers={"Content-Type": "application/json"}, method="POST")
                                with urlopen(request, timeout=10) as response:
                                    assert "C" in json.load(response)["replays"]
                            code = trial.wait(timeout=seconds + 45)
                            exit_codes.append(code)
                            print(f"{users} users: k6 exit {code}", flush=True)
                        finally:
                            if trial.poll() is None:
                                trial.terminate()
                                trial.wait(timeout=5)
            finally:
                server.terminate()
                server.wait(timeout=8)
    return any(exit_codes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k6", default="k6")
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--results", type=Path, default=ROOT / "state/load-results")
    args = parser.parse_args()
    if args.seconds < 3:
        parser.error("--seconds must be at least 3")
    sys.exit(run(args.k6, args.seconds, args.results.resolve()))
