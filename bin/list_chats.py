#!/usr/bin/env python3
"""List Eitaa dialogs (chats, groups, channels) via the sabereen bridge.

Read-only. Unread counts come from the dialogs themselves (there is no
separate get-unread tool). Peer ids/hashes in the output are what
read_chat.py / send_message.py need afterwards. Output shape is the
backend's raw result until a logged-in listing verifies the fields.
"""
import argparse
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from _mcp import call_tool, common_args


def main():
    parser = argparse.ArgumentParser(description="List Eitaa dialogs (read-only).")
    parser.add_argument("--limit", type=int, default=30,
                        help="How many dialogs (1-100).")
    parser.add_argument("--query", default=None,
                        help="Client-side filter on title/username (the server has no title filter).")
    common_args(parser)
    args = parser.parse_args()
    result = call_tool("eitaa_list_dialogs", {"limit": args.limit},
                       server_command=args.server_command, server_args=args.server_args)
    if args.query:
        q = args.query.casefold()
        dialogs = result.get("dialogs") if isinstance(result, dict) else None
        if isinstance(dialogs, list):
            def hay(d):
                return " ".join(str(d.get(k, "")) for k in ("title", "name", "username", "peer_id")).casefold()
            result = {**result, "dialogs": [d for d in dialogs if q in hay(d)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
