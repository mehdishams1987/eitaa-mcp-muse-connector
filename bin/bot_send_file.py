#!/usr/bin/env python3
"""UNTESTED STUB. Send one file to an Eitaa channel via Eitaayar (bot mode).

The Eitaayar account must be an admin of the target channel. The send is
only performed when --confirm is given. No credential is registered yet,
so this cannot succeed until the Eitaayar token is connected.
"""
import argparse
import json
import mimetypes
import os
import sys
import urllib.request
import uuid

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import url_with_surrogate_path_segment, read_json_response

API_HOSTS = ["eitaayar.ir"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def multipart(fields, file_path):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in fields.items():
        body += ("--%s\r\n" % boundary).encode()
        body += ('Content-Disposition: form-data; name="%s"\r\n\r\n' % name).encode()
        body += ("%s\r\n" % value).encode()
    name = os.path.basename(file_path)
    mime = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    with open(file_path, "rb") as handle:
        content = handle.read()
    body += ("--%s\r\n" % boundary).encode()
    body += ('Content-Disposition: form-data; name="file"; filename="%s"\r\n' % name).encode()
    body += ("Content-Type: %s\r\n\r\n" % mime).encode()
    body += content
    body += ("\r\n--%s--\r\n" % boundary).encode()
    return bytes(body), "multipart/form-data; boundary=%s" % boundary


def main():
    parser = argparse.ArgumentParser(description="Send one file to an Eitaa channel.")
    parser.add_argument("--chat-id", required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--caption", default=None)
    parser.add_argument("--confirm", action="store_true",
                        help="Required. Without it nothing is sent.")
    args = parser.parse_args()
    if not args.confirm:
        print("Refusing to send: pass --confirm to approve this exact file.", file=sys.stderr)
        sys.exit(2)
    if not os.path.isfile(args.file):
        print("File not found: %s" % args.file, file=sys.stderr)
        sys.exit(2)
    url = url_with_surrogate_path_segment(
        "https://eitaayar.ir/api/{}/sendFile", "custom.eitaa-mcp", allowed_hosts=API_HOSTS)
    fields = {"chat_id": args.chat_id}
    if args.caption:
        fields["caption"] = args.caption
    body, content_type = multipart(fields, args.file)
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": content_type}, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as response:
        print(json.dumps(read_json_response(response), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
