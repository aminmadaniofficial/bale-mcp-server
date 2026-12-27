"""
Messaging and conversation tools for Bale MCP Server.
"""

from typing import Any, Dict, List, Optional, Union
from mcp.server.mcpserver import MCPServer
from aiobale.types import InfoMessage, Peer, IntValue
from bale_mcp.session_manager import session_manager
from bale_mcp.utils import resolve_chat_type, format_message_summary, serialize_entity


import asyncio
import time
from aiobale.enums import ChatType

# In-memory cache for resolved chat titles to minimize RPC latency
_TITLE_CACHE: Dict[int, str] = {}


async def _resolve_title(client: Any, chat_id: int, peer_type_val: int) -> str:
    """Helper to resolve group or user title with caching and strict timeout."""
    if chat_id in _TITLE_CACHE:
        return _TITLE_CACHE[chat_id]

    try:
        # Group or SuperGroup or Channel
        if peer_type_val in (2, 3, 5):
            group = await asyncio.wait_for(client.get_full_group(chat_id), timeout=3.0)
            title = getattr(group, "title", f"Group {chat_id}") or f"Group {chat_id}"
            _TITLE_CACHE[chat_id] = title
            return title
        else:
            # Private chat / User
            user = await asyncio.wait_for(client.load_user(chat_id, ChatType.PRIVATE), timeout=3.0)
            name = getattr(user, "name", f"User {chat_id}") or f"User {chat_id}"
            _TITLE_CACHE[chat_id] = name
            return name
    except Exception:
        fallback = f"Chat {chat_id}"
        return fallback


def register_messaging_tools(server: MCPServer) -> None:
    """Registers messaging and dialog management tools on the MCP server."""

    @server.tool(
        name="bale_get_dialogs",
        description="Retrieve the list of recent chats, groups, and channels with resolved titles/names, unread counts, and last messages.",
    )
    async def bale_get_dialogs(
        limit: int = 30,
        offset_date: Optional[int] = None,
        exclude_pinned: bool = False,
        resolve_titles: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Fetches user dialogs/conversations.

        Args:
            limit: Maximum number of dialogs to return (default 30).
            offset_date: Optional timestamp in milliseconds. Defaults to current time for latest dialogs.
            exclude_pinned: Whether to exclude pinned dialogs.
            resolve_titles: Whether to resolve human-readable chat/group titles (default True).
        """
        client = await session_manager.get_client()
        eff_offset = int(time.time() * 1000) if (offset_date is None or offset_date <= 0) else offset_date

        try:
            dialogs = await client.load_dialogs(
                limit=limit,
                offset_date=eff_offset,
                exclude_pinned=exclude_pinned,
            )
        except Exception as e:
            return [{"error": f"Failed to retrieve dialogs: {e}"}]

        # Prepare base dialog items
        raw_items: List[Dict[str, Any]] = []
        for d in dialogs:
            peer = getattr(d, "peer", None)
            peer_id = getattr(peer, "id", None)
            peer_type_obj = getattr(peer, "type", None)
            peer_type_val = int(peer_type_obj.value if hasattr(peer_type_obj, "value") else peer_type_obj)
            unread_count = getattr(d, "unread_count", 0)
            top_message = getattr(d, "top_message", None)

            item: Dict[str, Any] = {
                "chat_id": peer_id,
                "peer_type": getattr(peer_type_obj, "name", str(peer_type_obj)),
                "_peer_type_val": peer_type_val,
                "unread_count": unread_count,
            }

            if top_message:
                item["last_message"] = format_message_summary(top_message)

            raw_items.append(item)

        # Concurrently resolve titles if requested
        if resolve_titles and raw_items:
            titles = await asyncio.gather(
                *(_resolve_title(client, item["chat_id"], item["_peer_type_val"]) for item in raw_items)
            )
            for item, title in zip(raw_items, titles):
                item["title"] = title
                item.pop("_peer_type_val", None)
        else:
            for item in raw_items:
                item.pop("_peer_type_val", None)

        return raw_items

    @server.tool(
        name="bale_search_dialogs",
        description="Search active dialogs, groups, and conversations by name/title (supports Persian or English) or chat ID.",
    )
    async def bale_search_dialogs(
        query: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Searches dialogs by title, username, or chat ID.

        Args:
            query: The search term (e.g. Persian group name, English word, or chat ID).
            limit: Maximum dialogs to inspect (default 50).
        """
        dialogs = await bale_get_dialogs(limit=limit, resolve_titles=True)
        clean_q = query.strip().lower()

        matched: List[Dict[str, Any]] = []
        for d in dialogs:
            title = str(d.get("title", "")).lower()
            chat_id_str = str(d.get("chat_id", ""))
            last_msg_text = str(d.get("last_message", {}).get("text", "")).lower()

            if clean_q in title or clean_q == chat_id_str or clean_q in last_msg_text:
                matched.append(d)

        return matched

    @server.tool(
        name="bale_get_chat_history",
        description="Fetch recent message history from a specific chat, group, or channel.",
    )
    async def bale_get_chat_history(
        chat_id: int,
        chat_type: str = "private",
        limit: int = 25,
        offset_date: int = -1,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves message history.

        Args:
            chat_id: The target chat, user, or group ID.
            chat_type: Chat type ('private', 'group', 'channel', or 'supergroup'). Default is 'private'.
            limit: Number of messages to retrieve (default 25).
            offset_date: Pagination timestamp offset (-1 for latest).
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        import time
        eff_offset = int(time.time() * 1000) if (offset_date is None or offset_date <= 0) else offset_date

        try:
            messages = await client.load_history(
                chat_id=chat_id,
                chat_type=resolved_type,
                limit=limit,
                offset_date=eff_offset,
            )
            return [format_message_summary(msg) for msg in messages]
        except Exception as e:
            return [{"error": f"Failed to retrieve history: {e}"}]

    @server.tool(
        name="bale_send_message",
        description="Send a text message to a user, group, or channel with optional reply support.",
    )
    async def bale_send_message(
        chat_id: int,
        text: str,
        chat_type: str = "private",
        reply_to_message_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Sends a message to the specified chat.

        Args:
            chat_id: Target user, group, or channel ID.
            text: Message body to send.
            chat_type: Chat type ('private', 'group', 'channel'). Default is 'private'.
            reply_to_message_id: Optional ID of the message to reply to.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        reply_to_obj = None
        if reply_to_message_id is not None:
            peer_type = client._resolve_peer_type(resolved_type)
            reply_to_obj = InfoMessage(
                peer=Peer(type=peer_type, id=chat_id),
                message_id=reply_to_message_id,
                date=IntValue(value=0),
            )

        res = await client.send_message(
            text=text,
            chat_id=chat_id,
            chat_type=resolved_type,
            reply_to=reply_to_obj,
        )

        if isinstance(res, list):
            return {
                "success": True,
                "messages": [format_message_summary(m) for m in res]
            }

        return {
            "success": True,
            "message": format_message_summary(res)
        }

    @server.tool(
        name="bale_edit_message",
        description="Edit an existing text message or media caption previously sent in a chat. Automatically falls back to media caption editing if text update is rejected by the server.",
    )
    async def bale_edit_message(
        chat_id: int,
        message_id: int,
        new_text: str,
        chat_type: str = "private",
        is_caption: bool = False,
    ) -> Dict[str, Any]:
        """
        Edits an existing message or media caption.

        Args:
            chat_id: Chat ID containing the message.
            message_id: The ID of the message to update.
            new_text: New text content or caption for the message.
            chat_type: Chat type ('private', 'group', 'channel'). Default is 'private'.
            is_caption: Explicitly mark this edit as a media caption update (default False).
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.edit_message(
                text=new_text,
                message_id=message_id,
                chat_id=chat_id,
                chat_type=resolved_type,
                is_caption=is_caption,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_edit_media_caption",
        description="Edit or update the caption of an existing media message (photo, video, GIF, audio, or document). Automatically resolves and sanitizes media protobuf metadata.",
    )
    async def bale_edit_media_caption(
        chat_id: int,
        message_id: int,
        caption: str,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Edits the caption of a media message.

        Args:
            chat_id: Chat ID containing the media message.
            message_id: The ID of the media message to update.
            caption: New caption text to apply.
            chat_type: Chat type ('private', 'group', 'channel'). Default is 'private'.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.edit_caption(
                caption=caption,
                message_id=message_id,
                chat_id=chat_id,
                chat_type=resolved_type,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_batch_edit_messages",
        description="Batch edit multiple messages or media captions in a single tool call to maximize throughput and avoid round-trip latency.",
    )
    async def bale_batch_edit_messages(
        chat_id: int,
        edits: List[Dict[str, Any]],
        chat_type: str = "private",
        delay_seconds: float = 0.05,
    ) -> Dict[str, Any]:
        """
        Performs batch message/caption edits for high efficiency.

        Args:
            chat_id: Target chat, group, or channel ID.
            edits: List of edits to perform, e.g. [{"message_id": 123, "text": "new text", "is_caption": False}].
            chat_type: Chat type ('private', 'group', 'channel'). Default is 'private'.
            delay_seconds: Anti-flood pause between edits in seconds (default 0.05).
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        results: List[Dict[str, Any]] = []
        succeeded = 0
        failed = 0

        for item in edits:
            msg_id = item.get("message_id")
            new_text = item.get("text", "")
            is_caption = bool(item.get("is_caption", False))

            if not msg_id:
                results.append({"success": False, "error": "Missing message_id in edit item"})
                failed += 1
                continue

            try:
                res = await client.edit_message(
                    text=new_text,
                    message_id=int(msg_id),
                    chat_id=chat_id,
                    chat_type=resolved_type,
                    is_caption=is_caption,
                )
                results.append({"message_id": msg_id, "success": True, "result": serialize_entity(res)})
                succeeded += 1
            except Exception as e:
                results.append({"message_id": msg_id, "success": False, "error": str(e)})
                failed += 1

            if delay_seconds > 0 and len(edits) > 1:
                await asyncio.sleep(delay_seconds)

        return {
            "total": len(edits),
            "succeeded": succeeded,
            "failed": failed,
            "results": results,
        }

    @server.tool(
        name="bale_delete_message",
        description="Delete a message from a chat.",
    )
    async def bale_delete_message(
        chat_id: int,
        message_id: int,
        chat_type: str = "private",
        just_me: bool = False,
    ) -> Dict[str, Any]:
        """
        Deletes a message.

        Args:
            chat_id: Chat ID containing the message.
            message_id: Message ID to delete.
            chat_type: Chat type ('private', 'group', 'channel').
            just_me: If True, delete only for current user; otherwise delete for everyone if allowed.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.delete_message(
                message_id=message_id,
                message_date=0,
                chat_id=chat_id,
                chat_type=resolved_type,
                just_me=just_me,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_forward_message",
        description="Forward an existing message to another chat or user.",
    )
    async def bale_forward_message(
        from_chat_id: int,
        from_chat_type: str,
        message_id: int,
        to_chat_id: int,
        to_chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Forwards a message from one chat to another.

        Args:
            from_chat_id: Source chat ID.
            from_chat_type: Source chat type ('private', 'group', 'channel').
            message_id: ID of the message to forward.
            to_chat_id: Target destination chat ID.
            to_chat_type: Target chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        src_type = resolve_chat_type(from_chat_type)
        dst_type = resolve_chat_type(to_chat_type)

        try:
            peer_type = client._resolve_peer_type(src_type)
            info_msg = InfoMessage(
                peer=Peer(type=peer_type, id=from_chat_id),
                message_id=message_id,
                date=IntValue(value=0),
            )

            res = await client.forward_message(
                message=info_msg,
                chat_id=to_chat_id,
                chat_type=dst_type,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_mark_chat_read",
        description="Mark all messages in a chat or group as read (seen).",
    )
    async def bale_mark_chat_read(
        chat_id: int,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Marks incoming messages in the chat as read.

        Args:
            chat_id: Chat ID to mark as read.
            chat_type: Chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.seen_chat(chat_id=chat_id, chat_type=resolved_type)
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_pin_message",
        description="[Messaging & Search] Pin a message in a private chat or group.",
    )
    async def bale_pin_message(
        chat_id: int,
        message_id: int,
        chat_type: str = "private",
        just_me: bool = False,
    ) -> Dict[str, Any]:
        """
        Pins a message.

        Args:
            chat_id: Chat ID.
            message_id: Message ID to pin.
            chat_type: Chat type ('private', 'group').
            just_me: If True, pin only for current user.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.pin_message(
                message_id=message_id,
                message_date=0,
                chat_id=chat_id,
                chat_type=resolved_type,
                just_me=just_me,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_unpin_message",
        description="[Messaging & Search] Unpin a specific message or unpin all messages in a chat.",
    )
    async def bale_unpin_message(
        chat_id: int,
        chat_type: str = "private",
        message_id: Optional[int] = None,
        unpin_all: bool = False,
    ) -> Dict[str, Any]:
        """
        Unpins a message or all messages in a chat.

        Args:
            chat_id: Chat ID.
            chat_type: Chat type ('private', 'group', 'channel').
            message_id: Specific message ID to unpin (ignored if unpin_all=True).
            unpin_all: If True, unpins all pinned messages in the chat.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        try:
            if unpin_all:
                res = await client.unpin_all(chat_id=chat_id, chat_type=resolved_type)
            else:
                if message_id is None:
                    return {"success": False, "error": "Provide message_id or set unpin_all=True."}
                res = await client.unpin_message(
                    message_id=message_id,
                    message_date=0,
                    chat_id=chat_id,
                    chat_type=resolved_type,
                )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_pinned_messages",
        description="[Messaging & Search] Retrieve pinned messages in a chat, group, or channel.",
    )
    async def bale_get_pinned_messages(
        chat_id: int,
        chat_type: str = "group",
    ) -> Dict[str, Any]:
        """
        Loads pinned messages for a chat.

        Args:
            chat_id: Chat ID.
            chat_type: Chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        try:
            res = await client.load_pinned_messages(chat_id=chat_id, chat_type=resolved_type)
            return {"success": True, "pinned": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_search_content",
        description="[Messaging & Search] Search messages across Bale or within a specific chat by text query.",
    )
    async def bale_search_content(
        query: str,
        chat_id: Optional[int] = None,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Searches message content on Bale.

        Args:
            query: Search keyword or phrase.
            chat_id: Optional chat ID to scope the search.
            chat_type: Chat type if chat_id is provided.
        """
        client = await session_manager.get_client()
        try:
            peer = None
            if chat_id is not None:
                peer_type = client._resolve_peer_type(resolve_chat_type(chat_type))
                peer = Peer(type=peer_type, id=chat_id)
            res = await client.search_content(query=query, peer=peer)
            return {"success": True, "results": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_chat",
        description="[Messaging & Search] Clear chat history or delete a chat/conversation.",
    )
    async def bale_manage_chat(
        chat_id: int,
        action: str = "clear",
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Clears or deletes a chat.

        Args:
            chat_id: Target chat ID.
            action: 'clear' (clear history) or 'delete' (delete chat).
            chat_type: Chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        try:
            if action.strip().lower() == "delete":
                res = await client.delete_chat(chat_id=chat_id, chat_type=resolved_type)
            else:
                res = await client.clear_chat(chat_id=chat_id, chat_type=resolved_type)
            return {"success": True, "action": action, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_dialog_state",
        description="[Messaging & Search] Archive, unarchive, pin, or unpin dialogs in the chat list.",
    )
    async def bale_manage_dialog_state(
        chat_id: int,
        action: str,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Changes dialog list state (archive/unarchive/pin/unpin).

        Args:
            chat_id: Target chat ID.
            action: One of 'archive', 'unarchive', 'pin', 'unpin'.
            chat_type: Chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        peer_type = client._resolve_peer_type(resolved_type)
        ex_peer = {"1": int(peer_type.value if hasattr(peer_type, "value") else peer_type), "2": chat_id}
        act = action.strip().lower()
        try:
            if act == "archive":
                res = await client.archive_dialogs(ex_peers=[ex_peer])
            elif act == "unarchive":
                res = await client.unarchive_dialogs(ex_peers=[ex_peer])
            elif act == "pin":
                res = await client.pin_dialogs(chat_id=chat_id, chat_type=resolved_type)
            elif act == "unpin":
                res = await client.unpin_dialogs(chat_id=chat_id, chat_type=resolved_type)
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_link_preview",
        description="[Messaging & Search] Fetch rich link preview metadata for a URL.",
    )
    async def bale_get_link_preview(url: str) -> Dict[str, Any]:
        """
        Retrieves link preview metadata from Bale.

        Args:
            url: Target URL string.
        """
        client = await session_manager.get_client()
        try:
            res = await client.get_link_preview(url=url)
            return {"success": True, "preview": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e) or type(e).__name__}

    @server.tool(
        name="bale_manage_scheduled",
        description="[Messaging & Search] Schedule, list, or cancel server-side scheduled text messages.",
    )
    async def bale_manage_scheduled(
        action: str,
        chat_id: Optional[int] = None,
        chat_type: str = "group",
        text: Optional[str] = None,
        scheduled_at: Optional[int] = None,
        task_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Manages scheduled text messages via Bale's native scheduler (aiobale >= 0.6.0).

        Args:
            action: One of 'schedule', 'list', or 'cancel'.
            chat_id: Target chat ID (required for 'schedule' and 'list').
            chat_type: Chat type ('private', 'group', 'channel').
            text: Message text to schedule (required for 'schedule').
            scheduled_at: Unix timestamp in seconds when the message should be sent (required for 'schedule').
            task_id: Scheduled task ID to cancel (required for 'cancel').
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "schedule":
                if chat_id is None or not text or scheduled_at is None:
                    return {
                        "success": False,
                        "error": "Provide chat_id, text, and scheduled_at (Unix seconds) for action='schedule'.",
                    }
                created_id = await client.schedule_message(
                    chat_id=chat_id,
                    text=text,
                    scheduled_at=int(scheduled_at),
                    chat_type=resolve_chat_type(chat_type),
                )
                return {"success": True, "action": act, "task_id": created_id}
            if act == "list":
                if chat_id is None:
                    return {"success": False, "error": "Provide chat_id for action='list'."}
                raw = await client.list_scheduled_tasks(
                    chat_id=chat_id,
                    chat_type=resolve_chat_type(chat_type),
                )
                decoded: Any = None
                if raw:
                    from aiobale.utils.protobuf import ProtoBuf

                    decoded = ProtoBuf().decode(raw)
                return {"success": True, "action": act, "tasks": serialize_entity(decoded)}
            if act == "cancel":
                if task_id is None:
                    return {"success": False, "error": "Provide task_id for action='cancel'."}
                await client.unschedule_task(int(task_id))
                return {"success": True, "action": act, "task_id": int(task_id)}
            return {"success": False, "error": f"Unknown action: {action}. Use 'schedule', 'list', or 'cancel'."}
        except Exception as e:
            return {"success": False, "error": str(e)}
