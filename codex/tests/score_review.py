"""Submit a completed REPORT_REVIEW.md worksheet to a local desk."""
import argparse
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("worksheet", type=Path)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    text = args.worksheet.read_text(encoding="utf-8-sig")
    reviewer = re.search(r"^Reviewer ID:[ \t]*(.*)$", text, re.M)
    pairs = re.findall(r"^### (P\d+)\s*$[\s\S]*?^Decision:[ \t]*(\w+)[ \t]*$", text, re.M)
    labels = dict(pairs)
    if not reviewer or reviewer[1].strip() in {"","____"} or set(labels.values()) - {"repost","independent","different","uncertain"} or len(labels) != 12:
        parser.error("Fill in the reviewer ID and all 12 decisions.")
    req = Request(f"http://127.0.0.1:{args.port}/api/evaluation", data=json.dumps(
        {"reviewer": reviewer[1].strip(),"labels":labels}).encode(), headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=30) as response:
        print(json.dumps(json.load(response),indent=2))

if __name__ == "__main__":
    main()
