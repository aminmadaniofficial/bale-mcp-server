# Bale MCP Server

<div align="center">

[![CI Test Suite](https://github.com/aminmadaniofficial/bale-mcp-server/actions/workflows/ci.yml/badge.svg)](https://github.com/aminmadaniofficial/bale-mcp-server/actions/workflows/ci.yml)
[![Tools](https://img.shields.io/badge/Tools-67%20Ready-success.svg)](#complete-mcp-tools-catalog-67-tools)
[![Powered by aiobale](https://img.shields.io/badge/Powered%20by-aiobale--py-3b82f6.svg)](https://github.com/aminmadaniofficial/aiobale)
[![Model Context Protocol](https://img.shields.io/badge/MCP-Standard-purple.svg)](https://modelcontextprotocol.io/)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Production-grade Model Context Protocol (MCP) server for Bale Messenger.**  
Enables AI agents and LLM clients to authenticate, read dialogs and chat histories, send text and media, manage groups and channels, handle contacts, and automate workflows on Bale user accounts.

</div>

---

## Key Highlights

- **Native Async Performance:** Built on [`aiobale-py`](https://github.com/aminmadaniofficial/aiobale) (`>=0.6.2`) and the official Python MCP SDK (`mcp.server.mcpserver`).
- **Dual Transport Support:** Supports both Bale Web (`WebSocket · gRPC-Web`) and native Android Actor MTProto (`TCP+TLS`) via `BALE_TRANSPORT=web|android`, with configurable `device_title`, `device_hash` (unique per session), `user_agent`, `proxy`, and `rate_limit`.
- **Multi-Account Sessions:** Auto-discovers and switches between `.bale` sessions on disk (`BALE_SESSIONS_DIR` and optional `BALE_FALLBACK_SESSIONS_DIR`).
- **Interactive & Programmatic Auth:** Supports CLI login (`bale-mcp login`) as well as MCP auth tools (`bale_auth_request_code`, `bale_auth_verify_code`, `bale_auth_verify_password`), active device management, and profile updates.
- **Full Messaging & Search:** Send, reply, edit, batch-edit captions, delete, forward, pin/unpin, archive, search content, and fetch link previews.
- **Media & File Transfers:** Upload and send photos, documents, videos, voice notes, audio, and GIFs, resolve CDN URLs, and download files.
- **Groups, Channels & Moderation:** Create/join/preview chats, manage invite links, promote/demote admins, moderate members, and manage topics and folders.
- **Engagement & Extras:** Emoji reactions, view counts, typing/online presence, polls, stories, post upvotes, and wallet status.
- **Local-First Security:** Session files and tokens stay strictly local and are excluded by `.gitignore`.

---

## Architecture

```mermaid
flowchart TD
    Client["LLM Client (Claude Desktop / Cursor / Antigravity / Cline)"]
    Server["Bale MCP Server (67 Tools)"]
    Tools["Tool Modules: Auth · Messaging · Media · Contacts · Groups · Engagement"]
    Pool["SessionManager (Multi-Account .bale Pool)"]
    Aiobale["aiobale Async Client (Web WS/gRPC-Web · Android Actor MTProto TCP+TLS)"]
    Bale["Bale Messenger Network"]

    Client -->|"JSON-RPC (STDIO / SSE / Streamable HTTP)"| Server
    Server --> Tools
    Tools --> Pool
    Pool --> Aiobale
    Aiobale -->|"WSS / HTTPS / TCP+TLS"| Bale
```

---

## Complete MCP Tools Catalog (67 Tools)

### Auth & Account (11 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_list_sessions` | List all available Bale user sessions stored locally on disk. |
| `bale_connect_session` | Connect or switch to a specific Bale account using session name or phone. |
| `bale_get_me` | Get profile information and connection status of the active account. |
| `bale_auth_request_code` | Request an SMS/Bale verification code for a new account login. |
| `bale_auth_verify_code` | Verify SMS/Bale authentication code to save a new `.bale` session. |
| `bale_auth_verify_password` | Submit Two-Factor Authentication (2FA) cloud password if required. |
| `bale_disconnect` | Disconnect the active account session. |
| `bale_get_auth_sessions` | List all active logged-in devices and sessions for the account. |
| `bale_terminate_session` | Terminate another active device session by session ID. |
| `bale_update_profile` | Update display name, `@username`, or bio/about. |
| `bale_check_username` | Check whether a `@username` is available on Bale. |

### Messaging & Search (18 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_get_dialogs` | Retrieve recent chats, groups, and channels with resolved titles, unread counts, and last messages. |
| `bale_search_dialogs` | Search dialogs and groups by title/name or chat ID. |
| `bale_get_chat_history` | Fetch recent message history from a chat, group, or channel. |
| `bale_send_message` | Send a text message to a user, group, or channel with optional reply support. |
| `bale_edit_message` | Edit an existing text message or media caption (automatic media fallback). |
| `bale_edit_media_caption` | Update caption of existing media (photos, videos, GIFs, docs) with metadata sanitization. |
| `bale_batch_edit_messages` | Batch edit multiple messages/captions in a single call with anti-flood throttling. |
| `bale_delete_message` | Delete a message from a chat (for self or everyone). |
| `bale_forward_message` | Forward an existing message to another chat or user. |
| `bale_mark_chat_read` | Mark all messages in a chat or group as read. |
| `bale_pin_message` | Pin a message in a private chat or group. |
| `bale_unpin_message` | Unpin a specific message or unpin all messages in a chat. |
| `bale_get_pinned_messages` | Retrieve pinned messages in a chat, group, or channel. |
| `bale_search_content` | Search messages across Bale or within a chat by text query. |
| `bale_manage_chat` | Clear chat history or delete a conversation. |
| `bale_manage_dialog_state` | Archive, unarchive, pin, or unpin dialogs in the chat list. |
| `bale_get_link_preview` | Fetch rich link preview metadata for a URL. |
| `bale_manage_scheduled` | Schedule, list, or cancel server-side scheduled text messages. |

### Media & Files (3 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_send_media` | Upload and send a photo, document, video, voice, audio, or GIF file. |
| `bale_get_file_url` | Get a temporary CDN download URL for a Bale file. |
| `bale_download_file` | Download a Bale file by `file_id` and `access_hash` to disk. |

### Contacts & Users (11 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_get_contacts` | Retrieve the saved contact list from the active account. |
| `bale_search_user` | Search for a user, bot, group, or channel by username or phone number. |
| `bale_get_user_info` | Get detailed profile information (name, about, username) by user ID. |
| `bale_import_contacts` | Import one or more contacts by phone number and name into the address book. |
| `bale_block_user` | Block a user by user ID. |
| `bale_unblock_user` | Unblock a previously blocked user by user ID. |
| `bale_get_blocked_users` | List all users currently blocked by the active account. |
| `bale_manage_contact` | Add or remove a contact by user ID. |
| `bale_edit_user_local_name` | Set or update a local contact nickname for a user. |
| `bale_search_contact` | Search for a Bale user by phone number. |
| `bale_load_avatars` | Load profile avatar metadata for a user ID. |

### Groups, Channels & Moderation (14 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_get_group_info` | Retrieve full information, settings, member count, and permissions for a group. |
| `bale_get_group_members` | Retrieve the list of members in a group or channel. |
| `bale_create_group` | Create a new group or broadcast channel with initial members. |
| `bale_invite_to_group` | Invite one or more users to an existing group or channel. |
| `bale_get_group_invite_url` | Get the permanent invitation link (URL) for a group or channel. |
| `bale_leave_group` | Leave a group or channel. |
| `bale_join_chat` | Join a group or channel via invite link/token or public `chat_id`. |
| `bale_get_group_preview` | Preview group/channel metadata from an invite link/token before joining. |
| `bale_edit_group_info` | Update title, about/description, or public `@username`/privacy. |
| `bale_revoke_group_link` | Revoke the current invite link and generate a new one. |
| `bale_manage_admin` | Promote/demote an admin or transfer group ownership. |
| `bale_moderate_member` | Kick a user, unban a user, or list banned users. |
| `bale_manage_topics` | List or create discussion topics in a group/channel. |
| `bale_manage_folders` | List dialog folders or create a new folder. |

### Engagement & Extras (10 Tools)
| Tool Name | Description |
| :--- | :--- |
| `bale_send_reaction` | Add an emoji reaction to a specific message. |
| `bale_remove_reaction` | Remove an emoji reaction from a message. |
| `bale_send_typing` | Send a typing indicator to a chat or group. |
| `bale_get_message_reactions` | Get reaction counts and reactors for a message. |
| `bale_get_message_views` | Get view counts for a channel/group message. |
| `bale_set_online` | Set online or offline presence status. |
| `bale_manage_poll` | Create a poll, vote in a poll, or fetch poll results. |
| `bale_manage_stories` | List, inspect, send, react, reply, or delete stories. |
| `bale_manage_upvote` | Upvote, revoke upvote, or list upvoters on a channel post. |
| `bale_get_wallet` | Retrieve active account's Bale wallet status and balance. |

---

## Installation & Setup

### 1. Prerequisites
- Python 3.10 or higher
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`

### 2. Install from Repository
```bash
git clone https://github.com/aminmadaniofficial/bale-mcp-server.git
cd bale-mcp-server

uv venv
source .venv/bin/activate
uv pip install -e .
```

### 3. Log In to Your Bale Account
```bash
bale-mcp login --phone 989XXXXXXXXX
```
Optional flags: `--bale-transport web|android`, `--device-title "Chrome_138.0.0.0, Linux"`, `--user-agent "..."`, `--proxy "http://127.0.0.1:7897"`.
This requests a verification code and saves the session locally in `./sessions/<phone>.bale`.

To view existing sessions:
```bash
bale-mcp list-sessions
```

### Environment Variables
| Variable | Default | Description |
| :--- | :--- | :--- |
| `BALE_SESSIONS_DIR` | `./sessions` | Directory storing `.bale` session files. |
| `BALE_FALLBACK_SESSIONS_DIR` | — | Optional secondary directory scanned when primary is empty. |
| `BALE_ACTIVE_SESSION` | — | Default session name or phone number. |
| `BALE_AUTO_CONNECT` | `true` | Auto-connect to the first available session on tool call. |
| `BALE_TRANSPORT` | `web` | `aiobale` transport (`web` or `android`). |
| `BALE_USER_AGENT` | auto | Custom `User-Agent` (auto-matched to OS in `aiobale >= 0.6.2`). |
| `BALE_DEVICE_TITLE` | auto | Optional default `device_title` for phone authentication. |
| `BALE_PROXY` | — | Optional HTTP/SOCKS proxy URL. |
| `BALE_RATE_LIMIT` | — | Optional minimum delay (seconds) between RPC requests. |
| `BALE_LOG_LEVEL` | `INFO` | Server logging level. |

---

## MCP Client Configuration

### Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "bale": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/bale-mcp-server",
        "run",
        "bale-mcp",
        "run"
      ],
      "env": {
        "BALE_SESSIONS_DIR": "/absolute/path/to/bale-mcp-server/sessions"
      }
    }
  }
}
```

### Antigravity IDE (`mcp_config.json`)
```json
{
  "mcpServers": {
    "bale": {
      "command": "/absolute/path/to/bale-mcp-server/.venv/bin/bale-mcp",
      "args": ["run"],
      "env": {
        "BALE_SESSIONS_DIR": "/absolute/path/to/bale-mcp-server/sessions"
      }
    }
  }
}
```

---

## Testing

```bash
pytest -v
```

---

## License

This project is licensed under the [MIT License](LICENSE).
