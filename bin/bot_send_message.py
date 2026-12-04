#!/usr/bin/env python3
"""UNTESTED STUB. Send one text message to an Eitaa channel via Eitaayar (bot mode).

The Eitaayar account must be an admin of the target channel. The send is
only performed when --confirm is given. No credential is registered yet,
so this cannot succeed until the Eitaayar token is connected.
"""
import argparse
import json
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import url_with_surrogate_path_segment, read_json_response

API_HOSTS = ["eitaayar.ir"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def main():
    parser = argparse.ArgumentParser(description="Send one text message to an Eitaa channel.")
    parser.add_argument("--chat-id", required=True)
    parser.add_argument("--text", required=True)
    parser.add_argument("--reply-to-message-id", default=None)
    parser.add_argument("--confirm", action="store_true",
                        help="Required. Without it nothing is sent.")
    args = parser.parse_args()
    if not args.confirm:
        print("Refusing to send: pass --confirm to approve this exact message.", file=sys.stderr)
        sys.exit(2)
    url = url_with_surrogate_path_segment(
        "https://eitaayar.ir/api/{}/sendMessage", "custom.eitaa-mcp", allowed_hosts=API_HOSTS)
    payload = {"chat_id": args.chat_id, "text": args.text}
    if args.reply_to_message_id:
        payload["reply_to_message_id"] = args.reply_to_message_id
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
        print(json.dumps(read_json_response(response), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
