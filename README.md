# eitaa-mcp-muse-connector

اتصال ایتا به Muse — با حساب شخصی خودت در ایتا چت‌ها را بخوان، جست‌وجو کن و پیام بفرست.

Eitaa MCP connector for Muse — read chats, search messages and send replies from your own Eitaa account.

> **وضعیت:** تاییدشده سرتاسری در ۵ دسامبر ۲۰۲۶ — ورود انجام شد، `list_dialogs` و `read_messages` زنده تست شدند، و تست سرعت: ۱۹۳ پیام در ۹ ثانیه؛ جاروی کامل اینباکس ۸۵۸ پیام در ۶۶٫۶ ثانیه (حدود ۷۷۳ پیام در دقیقه).
> **Status:** verified end-to-end on 2026-12-05 — login completed, `list_dialogs` and `read_messages` tested live, speed test: 193 messages in 9 seconds; full inbox sweep 858 messages in 66.6 seconds (~773 messages per minute).

جزئیات کامل در [CONNECTOR.md](CONNECTOR.md) است. Full details: [CONNECTOR.md](CONNECTOR.md).

---

## فارسی

### این چیست؟

این ریپو، کانکتور ایتا برای Muse است: به Muse اجازه می‌دهد با **حساب شخصی** شما در ایتا کار کند — نه با ربات. پل (bridge) سرور [sabereen/eitaa-mcp](https://github.com/sabereen/eitaa-mcp) است که با بک‌اند EitaaBun به سرورهای MTProto ایتا وصل می‌شود؛ بدون مرورگر، بدون Playwright.

دو مسیر دارد که عمداً جداست:

- **حالت حساب شخصی:** از طریق پل sabereen/eitaa-mcp و بک‌اند EitaaBun. خواندن هیچ‌وقت پیام را «خوانده‌شده» نمی‌کند.
- **حالت ربات:** مستقیم با API رسمی ایتایار (`eitaayar.ir`) و با توکن ربات.

### ابزارها — ۱۲ ابزار (در حالت `chat`)

**خواندن (۵):** `eitaa_status` ،`eitaa_list_dialogs` ،`eitaa_get_contacts` ،`eitaa_read_messages` ،`eitaa_search_chat`

**نوشتن (۷):** `eitaa_send_text` ،`eitaa_forward_messages` ،`eitaa_edit_message` ،`eitaa_mark_read` ،`eitaa_send_media` ،`eitaa_confirm_action` ،`eitaa_action_status`

ابزار جداگانه‌ای برای «خوانده‌نشده‌ها» نیست؛ تعداد خوانده‌نشده از `eitaa_list_dialogs` می‌آید. نوشتن دو مرحله‌ای است: اول پیش‌نمایش ساخته می‌شود و فقط با `eitaa_confirm_action` (بعد از تایید صریح انسان) اجرا می‌شود. `eitaa_delete_messages` پیش‌فرض پنهان است (فقط با `EITAA_ALLOW_DELETE=1`).

### نیازمندی‌ها

- Python 3.12 و Node.js 24
- پل sabereen/eitaa-mcp (نسخه‌ی `0.2.0`) و بک‌اند EitaaBun (قفل‌شده روی کامیت `7c03eaf0c8de5d81822441a179413e5ea18e8db2`)

### نصب

```bash
git clone https://github.com/sabereen/eitaa-mcp.git eitaa-mcp
cd eitaa-mcp
bash scripts/setup-local.sh   # .venv را می‌سازد، شماره را می‌پرسد و .env خصوصی می‌نویسد

git clone https://github.com/ghaemifard/EitaaBun.git EitaaBun
git -C EitaaBun checkout 7c03eaf0c8de5d81822441a179413e5ea18e8db2
npm --prefix EitaaBun install --ignore-scripts --no-audit --no-fund
.venv/bin/python scripts/harden_eitaabun.py EitaaBun
.venv/bin/python scripts/patch_eitaabun_auth.py EitaaBun
.venv/bin/python scripts/prepare_eitaabun_node.py EitaaBun
```

تست‌ها: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v` → ۱۲ تست، OK.

### ورود (یک بار، در ترمینال)

```bash
cd eitaa-mcp && bash scripts/login-eitaa.sh
```

اول کد را می‌فرستد، بعد کد ورود را می‌خواهد؛ کد به اپ ایتا یا پیامک می‌آید و خودتان در همان ترمینال تایپ می‌کنید (و اگر تایید دومرحله‌ای روشن باشد رمز آن را). نشست در `~/eitaSessions/` (پوشه 700، فایل 600) ذخیره می‌شود و بعد از ری‌استارت بک‌اند دوباره خوانده می‌شود، پس ورود معمولاً یک بار است. بک‌اند با `bin/eitaabun.sh` (start/stop/status/restart) اجرا می‌شود.

> نکته: اگر `send-code` با `ERR_PROXY_TUNNEL` رد شد، بک‌اند با اعتبار پروکسی قدیمی در حال اجراست؛ اول `bin/eitaabun.sh restart` بزنید تا اعتبار تازه را بگیرد.

### استفاده از هلپرها

هلپرها در `bin/` هستند و هر کدام یک ابزار را صدا می‌زنند:

```bash
# فهرست دیالوگ‌ها (خصوصی، گروه، کانال)
python3 bin/list_chats.py --limit 10

# خواندن یک چت (کانال/گروه شناسه‌ی منفی دارند)
python3 bin/read_chat.py --chat-id <id> --peer-type user --limit 20
python3 bin/read_chat.py --chat-id -<id> --peer-type channel --limit 20

# جست‌وجوی متن در یک چت
python3 bin/search_chat.py --chat-id <id> --peer-type user --query "..."

# ارسال پیام — دو مرحله‌ای، بدون --confirm هیچ‌چیز فرستاده نمی‌شود
python3 bin/send_message.py --chat-id <id> --peer-type user --text "..." --confirm

# ارسال عکس یا فایل (فقط از پوشه‌ی EITAA_MEDIA_ROOT)
python3 bin/send_file.py --chat-id <id> --peer-type user --path <file> --confirm
```

ابزارهای ربات (`bot_get_me.py` ،`bot_send_message.py` ،`bot_send_file.py`) به توکن ایتایار نیاز دارند؛ جزئیات در CONNECTOR.md است.

### امنیت

- **خواندن، خوانده‌شده نمی‌کند:** `eitaa_read_messages` صریحاً پیام را خوانده‌شده نمی‌کند.
- **نوشتن، تایید می‌خواهد:** هر ارسال اول پیش‌نمایش می‌سازد و فقط بعد از تایید صریح انسان با `eitaa_confirm_action` اجرا می‌شود.
- **سندباکس ارسال رسانه:** `eitaa_send_media` فقط از `EITAA_MEDIA_ROOT` فایل می‌فرستد.
- **نشست شما هرگز در این ریپو نیست:** نشست در `~/eitaSessions/` می‌ماند (دسترسی 600). آن را کپی یا آپلود نکنید. کلاینت MCP فقط پیکربندی غیرمحرمانه را به فرآیند فرزند می‌دهد؛ هرگز توکن، رمز، کد ورود یا کوکی رد نمی‌شود.
- **حذف پیش‌فرض خاموش است:** `eitaa_delete_messages` فقط با `EITAA_ALLOW_DELETE=1` فعال می‌شود.
- خودکارسازی حساب شخصی ممکن است با شرایط ایتا ناسازگار باشد و حساب را محدود کند.

### اعتبار

پل MCP از پروژه‌ی **[sabereen/eitaa-mcp](https://github.com/sabereen/eitaa-mcp)** است (نسخه‌ی `0.2.0`) و بک‌اند از **[ghaemifard/EitaaBun](https://github.com/ghaemifard/EitaaBun)** (کامیت قفل‌شده `7c03eaf0c8de5d81822441a179413e5ea18e8db2`). این ریپو فقط لایه‌ی کلاینت و هلپرهای Muse را دارد و پل و بک‌اند را شامل نمی‌شود. متشکریم از sabereen و ghaemifard.

---

## English

### What is this?

An Eitaa connector for Muse: it lets Muse work with **your own personal** Eitaa account — not a bot. The bridge is the [sabereen/eitaa-mcp](https://github.com/sabereen/eitaa-mcp) server, which connects to Eitaa's MTProto servers through the EitaaBun backend: no browser, no Playwright.

Two deliberately separate paths:

- **Personal-account mode:** via the sabereen/eitaa-mcp bridge and the EitaaBun backend. Reads never mark messages read.
- **Bot mode:** straight to the official Eitaayar API (`eitaayar.ir`) with a bot token.

### Tools — 12 tools (in `chat` write mode)

**Reads (5):** `eitaa_status`, `eitaa_list_dialogs`, `eitaa_get_contacts`, `eitaa_read_messages`, `eitaa_search_chat`

**Writes (7):** `eitaa_send_text`, `eitaa_forward_messages`, `eitaa_edit_message`, `eitaa_mark_read`, `eitaa_send_media`, `eitaa_confirm_action`, `eitaa_action_status`

There is no dedicated get-unread tool; unread counts come from `eitaa_list_dialogs`. Writing is two-step: a preview is proposed first and only runs with `eitaa_confirm_action` after explicit human approval. `eitaa_delete_messages` is hidden by default (only with `EITAA_ALLOW_DELETE=1`).

### Requirements

- Python 3.12 and Node.js 24
- The sabereen/eitaa-mcp bridge (v`0.2.0`) and the EitaaBun backend (pinned to commit `7c03eaf0c8de5d81822441a179413e5ea18e8db2`)

### Install

```bash
git clone https://github.com/sabereen/eitaa-mcp.git eitaa-mcp
cd eitaa-mcp
bash scripts/setup-local.sh   # creates .venv, asks for your phone, writes a private .env

git clone https://github.com/ghaemifard/EitaaBun.git EitaaBun
git -C EitaaBun checkout 7c03eaf0c8de5d81822441a179413e5ea18e8db2
npm --prefix EitaaBun install --ignore-scripts --no-audit --no-fund
.venv/bin/python scripts/harden_eitaabun.py EitaaBun
.venv/bin/python scripts/patch_eitaabun_auth.py EitaaBun
.venv/bin/python scripts/prepare_eitaabun_node.py EitaaBun
```

Tests: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v` → 12 tests, OK.

### Login (once, in a terminal)

```bash
cd eitaa-mcp && bash scripts/login-eitaa.sh
```

It sends the code first, then asks for it; the code arrives in your Eitaa app or by SMS and you type it in that same terminal (plus your two-step verification password if 2FA is on). The session is saved to `~/eitaSessions/` (folder 700, file 600) and reloaded after a backend restart, so login is normally a one-time step. The backend runs under `bin/eitaabun.sh` (start/stop/status/restart).

> Note: if `send-code` fails with `ERR_PROXY_TUNNEL`, the backend is running with a stale egress proxy credential; run `bin/eitaabun.sh restart` first so it picks up fresh credentials.

### Using the wrappers

Wrappers live in `bin/`; each one calls one MCP tool:

```bash
# List dialogs (DMs, groups, channels)
python3 bin/list_chats.py --limit 10

# Read one chat (channels/groups have negative ids)
python3 bin/read_chat.py --chat-id <id> --peer-type user --limit 20
python3 bin/read_chat.py --chat-id -<id> --peer-type channel --limit 20

# Search text in one chat
python3 bin/search_chat.py --chat-id <id> --peer-type user --query "..."

# Send a message — two-step, nothing is sent without --confirm
python3 bin/send_message.py --chat-id <id> --peer-type user --text "..." --confirm

# Send a photo or file (only from EITAA_MEDIA_ROOT)
python3 bin/send_file.py --chat-id <id> --peer-type user --path <file> --confirm
```

The bot helpers (`bot_get_me.py`, `bot_send_message.py`, `bot_send_file.py`) need an Eitaayar token; see CONNECTOR.md.

### Safety

- **Reads never mark read:** `eitaa_read_messages` explicitly does not mark messages as read.
- **Writes need approval:** every send first produces a preview and only runs after explicit human approval via `eitaa_confirm_action`.
- **Media send sandbox:** `eitaa_send_media` only sends files from `EITAA_MEDIA_ROOT`.
- **Your session is never in this repo:** the session stays in `~/eitaSessions/` (mode 600). Never copy or upload it. The MCP client passes only non-secret configuration to the child process; it never passes a token, password, login code or cookie.
- **Delete is off by default:** `eitaa_delete_messages` only activates with `EITAA_ALLOW_DELETE=1`.
- Automating a personal account may violate Eitaa's terms and can get the account limited.

### Credit

The MCP bridge is **[sabereen/eitaa-mcp](https://github.com/sabereen/eitaa-mcp)** (v`0.2.0`) and the backend is **[ghaemifard/EitaaBun](https://github.com/ghaemifard/EitaaBun)** (pinned commit `7c03eaf0c8de5d81822441a179413e5ea18e8db2`). This repo holds only the Muse client layer and wrappers, not the bridge or the backend. Thanks to sabereen and ghaemifard.
