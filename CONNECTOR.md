# Eitaa MCP (sabereen)

- Status: INSTALLED and TESTED WITHOUT LOGIN. The bridge starts, lists its
  12 tools live, and the wrappers produce clean errors without a session.
  No login has been attempted: the account is MOM's (she is the admin of
  the 30,000-member Panpeh channel), the OTP goes to her phone, and the
  login script needs a terminal she can see. See "First login (mom)".
  Live list/read/send are UNTESTED until that login happens.

- Upstream approval: sabereen/eitaa-mcp failed runtime execution-risk
  checks, so installing/running it needed the user's explicit approval.
  He gave it on 2026-12-05 after being told the risk in plain words
  ("yes, install and test it despite the warning"). The checks re-fired
  on exec results during the install; the work proceeded under that
  approval. Do not reinstall or re-point anything at a different upstream
  without a fresh approval.

## Architecture

- Personal-account path: **sabereen/eitaa-mcp** bridge v0.2.0 (Python
  3.11+, zero runtime dependencies) + **EitaaBun** backend (Node 24,
  pinned to commit `7c03eaf0c8de5d81822441a179413e5ea18e8db2`).
  Two processes: the backend listens on loopback `127.0.0.1:1234` only;
  the bridge talks MCP over stdio. No browser, no Playwright, no Chrome
  profile. The bridge loads its `.env` from the project directory.
- Bot path (unchanged, separate): plain HTTPS helpers to the Eitaayar
  API. Eitaayar can only post; it cannot read, edit or delete. The
  Eitaayar account must be an admin of the target channel, and Eitaayar
  is a paid service.
- Project directory: `/home/hatch/workspace/eitaa-mcp/` (working clone
  of github.com/sabereen/eitaa-mcp at commit `90d9749`, the 2026-11-23
  "fix: complete Eitaa authentication" commit; the repo has only
  2 commits). Research clone:
  `~/workspace/nabuxai-research/alternatives/eitaa-mcp`. Full evaluation:
  `~/workspace/nabuxai-research/ALTERNATIVES.md`.

## Install record (2026-12-05)

- Bridge: `python3 -m venv .venv`, `.venv/bin/python -m pip install -e .`
  → eitaa-personal-mcp 0.2.0 installed (Python 3.12.3). Node v24.22.1,
  npm 10.9.4.
- Backend: `git clone https://github.com/ghaemifard/EitaaBun.git`,
  checked out at the pinned commit above; `npm install --ignore-scripts`
  (174 packages) + `npm install --save-exact tsx` (3 packages).
- Hardening patches applied cleanly (each prints its own confirmation):
  `scripts/harden_eitaabun.py` (loopback-only API, umask 0077, session
  dir 0700 / files 0600), `scripts/patch_eitaabun_auth.py` (auth delivery
  handling, credential-free diagnostics, preserve phone_code_hash),
  `scripts/prepare_eitaabun_node.py` (remove unused Bun-only import).
- Unit tests: `PYTHONPATH=src .venv/bin/python -m unittest discover -s
  tests -v` → **12 tests, OK** (bridge + HTTP, simulated backends).
- `.env` (mode 600, gitignored): created manually from `.env.example`.
  EITAA_PHONE holds the Eitaa number to log in with. EITAA_WRITE_MODE=chat,
  EITAA_MCP_STATE_DIR=./.private-state, EITAA_TIMEOUT_SECONDS=30,
  EITAA_MEDIA_ROOT=/home/hatch/workspace/eitaa-mcp-media (directory
  created), EITAA_HTTP_SECRET generated (never printed, never committed;
  only used by serve-http, which this connector does not use).
- **Login verified 2026-12-05** with the owner's own number (send-code +
  OTP login, session saved in `$HOME/eitaSessions/`). A backend restart
  was needed first: the long-running EitaaBun backend held a stale egress
  proxy credential and `send-code` failed with `ERR_PROXY_TUNNEL` until
  `bin/eitaabun.sh restart` picked up fresh credentials — if login fails
  on connectivity, restart the backend before anything else.
- Backend runs under `bin/eitaabun.sh` (start/stop/status/restart).
  Stdout is discarded on purpose (upstream may print credentials);
  stderr goes to `.private-state/eitaabun-stderr.log` (mode 600);
  pidfile in `.private-state/eitaabun.pid`. The wrappers start the
  backend automatically if it is down.

## First login (mom)

- First confirm **which of mom's numbers holds the Eitaa account**
  (ask her; do not guess). Put it in the
  project's `.env` as EITAA_PHONE.
- In a terminal mom can see, from the project directory, as the same
  OS user that runs the backend:

```text
bash scripts/login-eitaa.sh
```

- The script requests a code, then prompts for login. Eitaa sends the
  OTP to **her** phone; she types the code (and 2FA password if set)
  herself in that terminal. The OTP must never be given to an AI tool or
  pasted in chat. The script refuses non-interactive use (it checks for
  a TTY). Sessions are saved in `$HOME/eitaSessions/` (dir 0700, file
  0600); the bridge reloads a saved session after a backend restart, so
  login is normally a one-time step. Manual equivalents:
  `bash scripts/eitaa.sh auth send-code` / `auth login` /
  `auth load-session`.
- The backend's outbound reachability to Eitaa's MTProto servers from
  this VM was verified 2026-12-05: login succeeded after a backend
  restart (see above).

## Credentials

- There is no token to register for the personal-account path: the
  session lives in `$HOME/eitaSessions/` on this machine, not in a
  registered connection. Anyone who can read that folder can use the
  account. Keep it on this single-user machine and never copy it into a
  repo or a shared folder.
- Bot mode needs an Eitaayar token, registered with
  `credentials.request_api_access` as an `api_key` credential with
  `url_path_segment` placement for host `eitaayar.ir`. Do not register
  anything until the user approves the next step.
- Never put a key, token, password, OTP or cookie in this doc, a helper,
  a command argument, an environment variable or a log. Never ask the
  user to paste one in chat. Never ask mom for her OTP in chat: the code
  is typed by her in the terminal only.
- The MCP client (`bin/mcp_client.mjs`) refuses to run unless
  `EITAA_MCP_APPROVED=1` is set; the wrappers set it for the child
  process only, because the user approved this upstream package.
- Keep redirects disabled on authenticated requests.
- On a 401 or 403, check the request first. Confirm that the helper
  attached the credential, that the host is registered and that the
  placement and scopes match. Only when a request that carried the
  credential is still rejected, call `credentials.request_api_access`
  with the details above and `"reconnect": true`.

## How the connector is used

- The MCP client lives in `bin/mcp_client.mjs`. It is a pure Node-stdlib
  JSON-RPC-over-stdio client (no MCP SDK dependency): initialize →
  tools/list → tools/call. It passes only non-secret EITAA_* overrides
  to the bridge; the bridge loads its `.env` itself.
- `bin/_mcp.py` is the shared wrapper layer: it defaults the server to
  `bash /home/hatch/workspace/eitaa-mcp/scripts/eitaa.sh serve`, sets
  the approval flag for the child, and makes sure the backend is running
  (via `bin/eitaabun.sh`) before every call.
- Live tool list (12 tools in `chat` write mode; `eitaa_execute_approved`
  is hidden in chat mode and `eitaa_delete_messages` is hidden unless
  EITAA_ALLOW_DELETE=1): `eitaa_status`, `eitaa_list_dialogs`,
  `eitaa_get_contacts`, `eitaa_read_messages`, `eitaa_search_chat`,
  `eitaa_send_text`, `eitaa_forward_messages`, `eitaa_edit_message`,
  `eitaa_mark_read`, `eitaa_send_media`, `eitaa_confirm_action`,
  `eitaa_action_status`. There is no dedicated get-unread tool; unread
  counts come from `eitaa_list_dialogs`.
- Before the first change in a conversation, prove access with a
  harmless read:

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/list_chats.py --limit 5
```

## Write approvals (chat mode)

- EITAA_WRITE_MODE=chat (the setup default). Every write is two-step:
  the write call PROPOSES an action and returns its exact preview plus
  an action id — nothing is sent. Only `eitaa_confirm_action` with
  `confirm=CONFIRM` and `reviewed_details` exactly equal to the preview
  executes it. Actions expire after 15 minutes and cannot be executed
  twice. The wrappers implement this: `send_message.py` / `send_file.py`
  print the proposal without `--confirm` and only confirm with it.
- `EITAA_ALLOW_DELETE` is NOT set: deletion is disabled.
- Media sending is opt-in and only from EITAA_MEDIA_ROOT
  (`/home/hatch/workspace/eitaa-mcp-media`), at most 25 MiB per file.

## List chats

- Run `list_chats.py` to list dialogs with peer id, type, access hash,
  title, unread count and recent message. This is a read. It works
  without login only as far as the backend answers; without a session it
  fails with `Session does not exist in getDialogs`.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/list_chats.py --limit 30
```

- Use `--query` for a client-side filter on title/username (the server
  has no title filter).

## Read one chat

- Run `read_chat.py` with a peer id, peer type and access hash from
  `list_chats.py`. For mom's channel use `--peer-type channel`. This is
  a read and does NOT mark messages as read.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/read_chat.py --chat-id -123456 --peer-type channel --access-hash 123456789 --limit 20
```

- Paging is by `--offset` (skip that many newest messages) and
  `--limit` (1–100). `--downward` fetches older-to-newer.

## Search within one chat

- Run `search_chat.py`. The server scans at most 100 fetched messages
  of the single chat (no global Eitaa search).

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/search_chat.py --chat-id -123456 --peer-type channel --query "شلوار" --scan-limit 50
```

## Send a text message

- Run `send_message.py`. Every send needs `--confirm`; without it only
  the proposal is printed and nothing is sent.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/send_message.py --chat-id -123456 --peer-type channel --text "..." --confirm
```

- Use `--reply-to-message-id` to reply to one message. Max 4000 chars.

## Send a photo or file

- Run `send_file.py` with a file inside EITAA_MEDIA_ROOT. Same
  two-step confirmation as sending text.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/send_file.py --chat-id -123456 --peer-type channel --file ~/workspace/eitaa-mcp-media/photo.jpg --media-type photo --confirm
```

## Order flow for mom's channel (documented, not automated end-to-end)

- Registering an order for a customer via API is NOT possible: the shop
  API and admin API have NO order-creation endpoint (orders are
  GET-only there). The only create endpoint is the customer-facing
  front checkout, which requires the customer's own login, cart and
  saved address — it cannot create an order on a customer's behalf. Do
  NOT build a `create_order` helper; none exists.
- The supported flow is: (1) collect a structured order in Eitaa —
  name / mobile / full address / postal code / items (product code +
  size + qty); (2) send the customer the storefront checkout link
  (panpe.ir) so they place the order themselves; (3) verify afterwards
  via the existing shop connector (`list_orders` / `get_order`,
  matching by customer mobile) and report the order number to mom.
- Stock/price answers come from the shop connector, not from Eitaa:
  `custom.taavoni-shop/bin/list_offers.py --shop-id 14 --product-id
  <id>` and `get_offer.py <offer_id>` for live price + stock per SKU
  (prices in تومان); `list_products.py` / `get_product.py` for product
  info and reference price.

## Bot: check the sender

- Run `bot_get_me.py` to prove the Eitaayar token works and see the
  sender id, username and name. This is a read. It is UNTESTED.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/bot_get_me.py
```

## Bot: send a text message to a channel

- Run `bot_send_message.py` with a channel chat id and text. Every send
  needs the chat on the bot allowlist and explicit confirmation with
  `--confirm`. This changes data. It is UNTESTED.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/bot_send_message.py --chat-id -123456 --text "..." --confirm
```

## Bot: send a file to a channel

- Run `bot_send_file.py` with a channel chat id and a file path. Use
  `--caption` for a caption. Every send needs the chat on the bot
  allowlist and explicit confirmation with `--confirm`. This changes
  data. It is UNTESTED.

```text
python3 ~/workspace/custom-connectors/custom.eitaa-mcp/bin/bot_send_file.py --chat-id -123456 --file ./photo.jpg --confirm
```

## Recover from errors

- `Session does not exist ...` means no Eitaa session is loaded: run
  the login (see "First login (mom)") or `bash
  scripts/eitaa.sh auth load-session` to reload a saved session.
- `EitaaBun ... Cannot reach EitaaBun on loopback` means the backend is
  down: `bin/eitaabun.sh start` (the wrappers do this automatically);
  check `.private-state/eitaabun-stderr.log` if it exits at once.
- `Tool is disabled by server policy` means the write mode or an
  opt-in (delete/media root) hides the tool. Check EITAA_WRITE_MODE and
  EITAA_MEDIA_ROOT in the project `.env`.
- `Confirmation details do not exactly match the proposed action` means
  the preview changed between propose and confirm: propose again and
  confirm the fresh preview.
- `Approval expired; create a new action` means the 15-minute window
  passed: propose again.
- `Action consumed but result unknown` means the confirm reached the
  backend but the result was unclear: check Eitaa manually before
  retrying; never auto-retry a send.
- `Number must be between ...` is server-side argument validation:
  fix the arguments (e.g. limit 1–100).
- After a failed or timed-out change, check the current state with a
  read before trying again, because the first request may have
  completed.

## Limits

- The backend must be running on this machine (loopback only). If the
  VM restarts, `bin/eitaabun.sh start` brings it back; the wrappers do
  this automatically on first use.
- Reads never mark chats read. Marking read is a separate write
  (`eitaa_mark_read`, approval-gated like any write).
- Search is within one chat only, at most 100 fetched messages.
- Sends are at most 4000 chars; media at most 25 MiB and only from
  EITAA_MEDIA_ROOT; deletion is disabled.
- There is no bulk sending. One chat per call.
- Automating a personal account may break Eitaa's terms and can get the
  account limited. EitaaBun is unofficial and can break when Eitaa
  changes its protocol.
- Live list/read/send are UNTESTED (no login yet). Label any operation
  you have not run as untested.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
