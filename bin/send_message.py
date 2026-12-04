#!/usr/bin/env python3
"""Send one text message on Eitaa via the sabereen bridge (two-step).

Step 1 (always): eitaa_send_text PROPOSES the send and returns the exact
preview plus an action id. Nothing is sent yet. The preview is printed.
Step 2 (only with --confirm): eitaa_confirm_action executes the proposal,
with reviewed_details copied EXACTLY from the preview. The action expires
after 15 minutes and cannot be executed twice.

Without --confirm this helper only proposes and exits 0 — use it to show
the exact recipient and text for approval first.
"""
import argparse
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from _mcp import call_tool, common_args
from read_chat import peer_args


def main():
    parser = argparse.ArgumentParser(description="Send one Eitaa text message (two-step, needs --confirm).")
    peer_args(parser)
    parser.add_argument("--text", required=True, help="Message text (max 4000 chars).")
    parser.add_argument("--reply-to-message-id", type=int, default=None,
                        help="Message id to reply to.")
    parser.add_argument("--confirm", action="store_true",
                        help="Required to actually send. Without it, only the proposal is printed.")
    common_args(parser)
    args = parser.parse_args()
    payload = {
        "peer_id": args.chat_id,
        "peer_type": args.peer_type,
        "access_hash": args.access_hash,
        "message": args.text,
    }
    if args.reply_to_message_id is not None:
        payload["reply_to"] = args.reply_to_message_id
    proposal = call_tool("eitaa_send_text", payload,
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
