#!/usr/bin/env python3
"""Search text within ONE Eitaa chat via the sabereen bridge.

Read-only. The server scans at most 100 fetched messages of the single
chat (no global Eitaa search). Matching is a plain substring match on the
fetched messages.
"""
import argparse
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from _mcp import call_tool, common_args
from read_chat import peer_args


def main():
    parser = argparse.ArgumentParser(description="Search text within one Eitaa chat.")
    peer_args(parser)
    parser.add_argument("--query", required=True, help="Text to find in the chat's recent messages.")
    parser.add_argument("--scan-limit", type=int, default=30,
                        help="How many recent messages to scan (1-100).")
    parser.add_argument("--offset", type=int, default=0)
    common_args(parser)
    args = parser.parse_args()
    payload = {
        "peer_id": args.chat_id,
        "peer_type": args.peer_type,
        "access_hash": args.access_hash,
        "query": args.query,
        "scan_limit": args.scan_limit,
        "offset": args.offset,
    }
    result = call_tool("eitaa_search_chat", payload,
                       server_command=args.server_command, server_args=args.server_args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
