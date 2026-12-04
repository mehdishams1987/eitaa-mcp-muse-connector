#!/usr/bin/env python3
"""Read messages of one Eitaa peer via the sabereen bridge.

Read-only: reading does NOT mark messages as read (marking read is a
separate write via eitaa_mark_read). peer_id / peer_type / access_hash
come from list_chats.py output. For mom's channel use peer_type=channel.
"""
import argparse
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from _mcp import call_tool, common_args


def peer_args(parser):
    parser.add_argument("--chat-id", required=True,
                        help="Peer id from list_chats.py (channels/groups are negative).")
    parser.add_argument("--peer-type", required=True, choices=["user", "chat", "channel"],
                        help="user = DM, chat = legacy group, channel = supergroup/channel.")
    parser.add_argument("--access-hash", default="0",
                        help="Peer access_hash from list_chats.py (use string for large 64-bit values).")


def main():
    parser = argparse.ArgumentParser(description="Read one Eitaa chat.")
    peer_args(parser)
    parser.add_argument("--limit", type=int, default=20, help="Messages to fetch (1-100).")
    parser.add_argument("--offset", type=int, default=0, help="Skip this many newest messages.")
    parser.add_argument("--downward", action="store_true", help="Fetch older-to-newer instead of newest-first.")
    common_args(parser)
    args = parser.parse_args()
    payload = {
        "peer_id": args.chat_id,
        "peer_type": args.peer_type,
        "access_hash": args.access_hash,
        "limit": args.limit,
        "offset": args.offset,
        "downward": args.downward,
    }
    result = call_tool("eitaa_read_messages", payload,
                       server_command=args.server_command, server_args=args.server_args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
