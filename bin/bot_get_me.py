#!/usr/bin/env python3
"""UNTESTED STUB. Check the Eitaayar sender (Eitaa bot mode, direct API call).

No credential is registered yet, so this cannot succeed until the
Eitaayar token is connected. The token is never in this file: it arrives
as a surrogate in the URL path and is swapped in by the platform.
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
    parser = argparse.ArgumentParser(description="Check the Eitaayar sender.")
    parser.parse_args()
    url = url_with_surrogate_path_segment(
        "https://eitaayar.ir/api/{}/getMe", "custom.eitaa-mcp", allowed_hosts=API_HOSTS)
    data = json.dumps({}).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
        print(json.dumps(read_json_response(response), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
