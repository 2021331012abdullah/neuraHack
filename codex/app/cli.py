"""Operate the same local SQLite desk used by the API."""
import argparse
import json
import os
from pathlib import Path

from .data import Pack, SCENARIOS
from .main import PACK_PATH, ROOT
from .service import CSV_SOURCES, Desk


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, default=os.getenv("NEURAHACK_PACK", PACK_PATH))
    parser.add_argument("--db", type=Path, default=os.getenv("NEURAHACK_DB", ROOT / "state" / "desk.sqlite3"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    commands.add_parser("reset")
    commands.add_parser("invalid")
    replay = commands.add_parser("replay")
    replay.add_argument("scenarios", nargs="+", choices=SCENARIOS)
    replay.add_argument("--closure-only", action="store_true")
    ingest = commands.add_parser("ingest")
    ingest.add_argument("source", choices=CSV_SOURCES)
    ingest.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.command == "replay" and args.closure_only and args.scenarios != ["E"]:
        parser.error("--closure-only requires scenario E")
    desk = Desk(Pack(args.pack), args.db)
    if args.command == "replay":
        result = desk.replay(args.scenarios, args.closure_only)
    elif args.command == "reset":
        result = desk.reset()
    elif args.command == "invalid":
        result = desk.invalid()
    elif args.command == "ingest":
        result = desk.ingest(args.source, args.file.read_text(encoding="utf-8-sig"))
    else:
        result = desk.read()
    summary = {key: result[key] for key in ("snapshot_id", "as_of", "ingest_status", "replays", "rejects")}
    summary["actions"] = len(result["entries"])
    if result["audit"]:
        summary["last_event"] = result["audit"][-1]["kind"]
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
