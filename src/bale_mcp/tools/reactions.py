"""
Reactions and presence tools for Bale MCP Server.
"""

from typing import Any, Dict, List, Optional
from mcp.server.mcpserver import MCPServer
from aiobale.types import OtherMessage
from aiobale.enums import TypingMode
from bale_mcp.session_manager import session_manager
from bale_mcp.utils import resolve_chat_type, serialize_entity


def register_reactions_tools(server: MCPServer) -> None:
    """Registers reactions and presence indicators on the MCP server."""

    @server.tool(
        name="bale_send_reaction",
        description="Add an emoji reaction (e.g. 👍, ❤️, 🔥) to a specific message in a chat.",
    )
    async def bale_send_reaction(
        chat_id: int,
        message_id: int,
        emoji: str,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Adds an emoji reaction to a message.

        Args:
            chat_id: Chat ID where the message is located.
            message_id: ID of the message to react to.
            emoji: Emoji character (e.g. '👍', '❤️', '🔥', '😂').
            chat_type: Chat type ('private', 'group', 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        msg_ref = OtherMessage(message_id=message_id, date=0)
        try:
            res = await client.set_reaction(
                emojy=emoji,
                message=msg_ref,
                chat_id=chat_id,
                chat_type=resolved_type,
            )
            return {"success": True, "reactions": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_remove_reaction",
        description="Remove an emoji reaction from a message in a chat.",
    )
    async def bale_remove_reaction(
        chat_id: int,
        message_id: int,
        emoji: str,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Removes an emoji reaction.

        Args:
            chat_id: Chat ID.
            message_id: Message ID.
            emoji: Emoji to remove.
            chat_type: Chat type.
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        msg_ref = OtherMessage(message_id=message_id, date=0)
        try:
            res = await client.remove_reaction(
                emojy=emoji,
                message=msg_ref,
                chat_id=chat_id,
                chat_type=resolved_type,
            )
            return {"success": True, "reactions": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_send_typing",
        description="[Engagement & Extras] Send a typing action indicator to a chat or group.",
    )
    async def bale_send_typing(
        chat_id: int,
        chat_type: str = "private",
    ) -> Dict[str, Any]:
        """
        Triggers typing presence in a chat.

        Args:
            chat_id: Chat ID.
            chat_type: Chat type ('private', 'group').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)

        try:
            res = await client.start_typing(
                chat_id=chat_id,
                chat_type=resolved_type,
                typing_mode=TypingMode.TEXT,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_message_reactions",
        description="[Engagement & Extras] Get reaction counts and reactors for a message.",
    )
    async def bale_get_message_reactions(
        chat_id: int,
        message_id: int,
        chat_type: str = "group",
        emoji: Optional[str] = None,
        message_date: int = 0,
    ) -> Dict[str, Any]:
        """
        Fetches reactions on a message (summary or specific emoji reactor list).

        Args:
            chat_id: Chat ID.
            message_id: Target message ID.
            chat_type: Chat type ('private', 'group', 'channel').
            emoji: Optional emoji to list specific users who reacted with it.
            message_date: Optional message timestamp in milliseconds (defaults to 0).
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        msg_ref = OtherMessage(message_id=message_id, date=message_date)
        try:
            if emoji:
                res = await client.get_reaction_list(
                    chat_id=chat_id, chat_type=resolved_type, message=msg_ref, emoji=emoji
                )
            else:
                res = await client.get_message_reactions(
                    chat_id=chat_id, chat_type=resolved_type, message=msg_ref
                )
            return {"success": True, "reactions": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e) or type(e).__name__}

    @server.tool(
        name="bale_get_message_views",
        description="[Engagement & Extras] Get view counts for a channel/group message.",
    )
    async def bale_get_message_views(
        chat_id: int,
        message_id: int,
        chat_type: str = "channel",
    ) -> Dict[str, Any]:
        """
        Fetches view count for a message.

        Args:
            chat_id: Channel or group ID.
            message_id: Message ID.
            chat_type: Chat type (default 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        try:
            res = await client.get_message_views(
                chat_id=chat_id, chat_type=resolved_type, message_id=message_id
            )
            return {"success": True, "views": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_set_online",
        description="[Engagement & Extras] Set online or offline presence status.",
    )
    async def bale_set_online(is_online: bool = True, timeout: int = 30000) -> Dict[str, Any]:
        """
        Updates online status.

        Args:
            is_online: True for online, False for offline.
            timeout: Duration in milliseconds (default 30000).
        """
        client = await session_manager.get_client()
        try:
            res = await client.set_online(is_online=is_online, timeout=timeout)
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_poll",
        description="[Engagement & Extras] Create a poll, vote in a poll, or fetch poll results.",
    )
    async def bale_manage_poll(
        action: str,
        chat_id: Optional[int] = None,
        chat_type: str = "group",
        question: Optional[str] = None,
        options: Optional[List[str]] = None,
        is_anonymous: bool = True,
        is_multiple: bool = False,
        poll_id: Optional[int] = None,
        option_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        Creates, votes on, or inspects polls.

        Args:
            action: 'create', 'vote', or 'results'.
            chat_id: Chat ID (required for 'create').
            chat_type: Chat type for 'create' (default 'group').
            question: Poll question (for 'create').
            options: List of option strings (for 'create').
            is_anonymous: Whether votes are anonymous (default True).
            is_multiple: Allow multiple choices (default False).
            poll_id: Poll ID (required for 'vote' and 'results').
            option_ids: Chosen option indices (for 'vote').
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "create":
                if chat_id is None or not question or not options:
                    return {"success": False, "error": "chat_id, question, and options are required for create."}
                res = await client.create_poll(
                    chat_id=chat_id,
                    chat_type=resolve_chat_type(chat_type),
                    question=question,
                    options=options,
                    is_anonymous=is_anonymous,
                    is_multiple=is_multiple,
                )
            elif act == "vote":
                if poll_id is None or not option_ids:
                    return {"success": False, "error": "poll_id and option_ids are required for vote."}
                res = await client.vote_poll(poll_id=poll_id, option_ids=option_ids)
            elif act == "results":
                if poll_id is None:
                    return {"success": False, "error": "poll_id is required for results."}
                res = await client.get_poll_results(poll_id=poll_id)
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_stories",
        description="[Engagement & Extras] List stories, get story details/viewers, send/reply/react/delete stories.",
    )
    async def bale_manage_stories(
        action: str = "list",
        story_id: Optional[str] = None,
        file_path: Optional[str] = None,
        caption: Optional[str] = None,
        emoji: Optional[str] = None,
        reply_text: Optional[str] = None,
        owner_user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Manages Bale stories.

        Args:
            action: 'list', 'get', 'viewers', 'send', 'react', 'reply', or 'delete'.
            story_id: Story ID (for 'get', 'viewers', 'react', 'reply', 'delete').
            file_path: Local media path (for 'send').
            caption: Optional caption (for 'send').
            emoji: Reaction emoji (for 'react').
            reply_text: Reply text (for 'reply').
            owner_user_id: Story owner user ID (for 'reply').
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "list":
                res = await client.get_stories()
            elif act == "get":
                res = await client.get_story(story_id=story_id or "")
            elif act == "viewers":
                res = await client.get_story_viewers(story_id=story_id or "")
            elif act == "send":
                if not file_path:
                    return {"success": False, "error": "file_path is required for send."}
                res = await client.send_story(file=file_path, caption=caption)
            elif act == "react":
                res = await client.react_story(story_id=story_id or "", emoji=emoji or "❤️")
            elif act == "reply":
                res = await client.reply_to_story(
                    story_id=story_id or "",
                    text=reply_text or "",
                    owner_user_id=owner_user_id,
                )
            elif act == "delete":
                res = await client.delete_story(story_id=story_id or "")
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_upvote",
        description="[Engagement & Extras] Upvote, revoke upvote, or list upvoters on a channel post.",
    )
    async def bale_manage_upvote(
        chat_id: int,
        message_id: int,
        action: str = "upvote",
        chat_type: str = "channel",
    ) -> Dict[str, Any]:
        """
        Manages post upvotes.

        Args:
            chat_id: Channel or group ID.
            message_id: Post message ID.
            action: 'upvote', 'revoke', or 'list'.
            chat_type: Chat type (default 'channel').
        """
        client = await session_manager.get_client()
        resolved_type = resolve_chat_type(chat_type)
        act = action.strip().lower()
        try:
            if act == "revoke":
                res = await client.revoke_upvote(
                    chat_id=chat_id, chat_type=resolved_type, message_id=message_id
                )
            elif act == "list":
                res = await client.get_upvoters(
                    chat_id=chat_id, chat_type=resolved_type, message_id=message_id
                )
            else:
                res = await client.upvote_post(
                    chat_id=chat_id, chat_type=resolved_type, message_id=message_id
                )
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_wallet",
        description="[Engagement & Extras] Retrieve active account's Bale wallet status and balance.",
    )
    async def bale_get_wallet() -> Dict[str, Any]:
        """Retrieves Bale wallet details."""
        client = await session_manager.get_client()
        try:
            res = await client.get_wallet()
            return {"success": True, "wallet": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}
