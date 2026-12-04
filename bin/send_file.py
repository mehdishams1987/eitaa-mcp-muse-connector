#!/usr/bin/env python3
"""Send a photo or file on Eitaa via the sabereen bridge (two-step).

Opt-in: the file must live inside EITAA_MEDIA_ROOT
(/home/hatch/workspace/eitaa-mcp-media by default) and be at most 25 MiB.
Same two-step flow as send_message.py: propose first, then confirm with
--confirm using the exact preview. Without --confirm nothing is sent.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from _mcp import call_tool, common_args
from read_chat import peer_args

MEDIA_ROOT = os.environ.get("EITAA_MEDIA_ROOT", "/home/hatch/workspace/eitaa-mcp-media")


def main():
    parser = argparse.ArgumentParser(description="Send a photo/file on Eitaa (two-step, needs --confirm).")
    peer_args(parser)
    parser.add_argument("--file", required=True,
                        help="File inside EITAA_MEDIA_ROOT (max 25 MiB).")
    parser.add_argument("--media-type", default="file", choices=["photo", "file"])
    parser.add_argument("--caption", default="", help="Caption (max 1000 chars).")
    parser.add_argument("--confirm", action="store_true",
                        help="Required to actually send. Without it, only the proposal is printed.")
    common_args(parser)
    args = parser.parse_args()
    path = os.path.abspath(os.path.expanduser(args.file))
    root = os.path.abspath(os.path.expanduser(MEDIA_ROOT))
    if not path.startswith(root + os.sep) or not os.path.isfile(path):
        print(f"Refusing: file must be an existing file inside EITAA_MEDIA_ROOT ({root}).", file=sys.stderr)
        sys.exit(2)
    if os.path.getsize(path) > 25 * 1024 * 1024:
        print("Refusing: file is larger than the 25 MiB safety cap.", file=sys.stderr)
        sys.exit(2)
    payload = {
        "peer_id": args.chat_id,
        "peer_type": args.peer_type,
        "access_hash": args.access_hash,
        "path": path,
        "media_type": args.media_type,
        "caption": args.caption,
    }
    proposal = call_tool("eitaa_send_media", payload,
                         server_command=args.server_command, server_args=args.server_args)
    if not args.confirm:
        print(json.dumps({**proposal, "sent": False,
                          "note": "NOT SENT. Re-run with --confirm to execute this exact proposal within 15 minutes."},
                         ensure_ascii=False, indent=2))
        return
    if not isinstance(proposal, dict) or "id" not in proposal or "preview" not in proposal:
        print("Cannot confirm: the proposal did not contain an action id and preview.", file=sys.stderr)
        print(json.dumps(proposal, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)
    result = call_tool("eitaa_confirm_action", {
        "action_id": proposal["id"],
        "confirm": "CONFIRM",
        "reviewed_details": proposal["preview"],
    }, server_command=args.server_command, server_args=args.server_args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
