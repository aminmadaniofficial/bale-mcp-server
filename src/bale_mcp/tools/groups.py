"""
Group and channel management tools for Bale MCP Server.
"""

from typing import Any, Dict, List, Optional
from mcp.server.mcpserver import MCPServer
from aiobale.enums import GroupType
from bale_mcp.session_manager import session_manager
from bale_mcp.utils import serialize_entity


def register_groups_tools(server: MCPServer) -> None:
    """Registers group and channel management tools on the MCP server."""

    @server.tool(
        name="bale_get_group_info",
        description="Retrieve full information, settings, member count, and permissions for a group or channel.",
    )
    async def bale_get_group_info(
        group_id: int,
    ) -> Dict[str, Any]:
        """
        Fetches detailed information about a group or channel.

        Args:
            group_id: The group or channel ID.
        """
        client = await session_manager.get_client()
        try:
            full_group = await client.get_full_group(chat_id=group_id)
            return {"success": True, "group": serialize_entity(full_group)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_group_members",
        description="Retrieve the list of members in a group or channel.",
    )
    async def bale_get_group_members(
        group_id: int,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves group members.

        Args:
            group_id: The group ID.
            limit: Maximum members to return (default 50).
        """
        client = await session_manager.get_client()
        try:
            members = await client.load_members(chat_id=group_id, limit=limit)
            return [serialize_entity(m) for m in members]
        except Exception as e:
            return [{"error": str(e)}]

    @server.tool(
        name="bale_create_group",
        description="Create a new group or channel on Bale with initial members.",
    )
    async def bale_create_group(
        title: str,
        user_ids: Optional[List[int]] = None,
        is_channel: bool = False,
        username: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Creates a new group or channel.

        Args:
            title: Title/name of the group or channel.
            user_ids: Optional list of user IDs to add initially.
            is_channel: Set to True to create a broadcast Channel; otherwise creates a Group.
            username: Optional public @username for public groups/channels.
        """
        client = await session_manager.get_client()
        target_type = GroupType.CHANNEL if is_channel else GroupType.GROUP
        users_tuple = tuple(user_ids or [])

        try:
            res = await client.create_group(
                title=title,
                username=username,
                users=users_tuple,
                group_type=target_type,
            )
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_invite_to_group",
        description="Invite one or more users to an existing group or channel.",
    )
    async def bale_invite_to_group(
        group_id: int,
        user_ids: List[int],
    ) -> Dict[str, Any]:
        """
        Invites users to a group.

        Args:
            group_id: The group ID.
            user_ids: List of user IDs to invite.
        """
        client = await session_manager.get_client()
        try:
            res = await client.invite_users(chat_id=group_id, users=user_ids)
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_group_invite_url",
        description="Get the permanent invitation link (URL) for a group or channel.",
    )
    async def bale_get_group_invite_url(
        group_id: int,
    ) -> Dict[str, Any]:
        """
        Fetches the invite URL for a group.

        Args:
            group_id: Target group ID.
        """
        client = await session_manager.get_client()
        try:
            url = await client.get_group_link(chat_id=group_id)
            return {"success": True, "url": getattr(url, "url", str(url))}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_leave_group",
        description="[Groups & Channels] Leave a group or channel.",
    )
    async def bale_leave_group(
        group_id: int,
    ) -> Dict[str, Any]:
        """
        Leaves a group.

        Args:
            group_id: Group ID to leave.
        """
        client = await session_manager.get_client()
        try:
            res = await client.leave_group(chat_id=group_id)
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_join_chat",
        description="[Groups & Channels] Join a group or channel by invite link/token OR by public chat_id.",
    )
    async def bale_join_chat(
        invite_link_or_token: Optional[str] = None,
        chat_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Joins a group or channel.

        Args:
            invite_link_or_token: Invite URL (e.g. ble.ir/join/...) or token.
            chat_id: Public group/channel ID to join directly.
        """
        client = await session_manager.get_client()
        try:
            if invite_link_or_token:
                res = await client.join_chat(invite_link_or_token)
            elif chat_id is not None:
                res = await client.join_public_chat(chat_id)
            else:
                return {"success": False, "error": "Provide invite_link_or_token or chat_id."}
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_group_preview",
        description="[Groups & Channels] Preview group or channel metadata from an invite link/token before joining.",
    )
    async def bale_get_group_preview(invite_link_or_token: str) -> Dict[str, Any]:
        """
        Previews a group/channel by invite link or token.

        Args:
            invite_link_or_token: Invite URL or token.
        """
        client = await session_manager.get_client()
        try:
            res = await client.get_group_preview(invite_link_or_token)
            return {"success": True, "group": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_edit_group_info",
        description="[Groups & Channels] Update a group/channel title, about/description, or public @username / privacy.",
    )
    async def bale_edit_group_info(
        group_id: int,
        title: Optional[str] = None,
        about: Optional[str] = None,
        username: Optional[str] = None,
        make_private: bool = False,
    ) -> Dict[str, Any]:
        """
        Updates group or channel settings.

        Args:
            group_id: Target group or channel ID.
            title: New title.
            about: New description/about text.
            username: Public @username (makes group/channel public).
            make_private: Set True to remove public @username and make private.
        """
        client = await session_manager.get_client()
        updated: Dict[str, Any] = {}
        try:
            if title is not None:
                updated["title"] = serialize_entity(await client.edit_group_title(title=title, chat_id=group_id))
            if about is not None:
                updated["about"] = serialize_entity(await client.edit_group_about(about=about, chat_id=group_id))
            if make_private:
                updated["privacy"] = serialize_entity(await client.make_group_private(chat_id=group_id))
            elif username is not None:
                updated["username"] = serialize_entity(
                    await client.make_group_public(chat_id=group_id, username=username.lstrip("@"))
                )
            return {"success": True, "updated": updated}
        except Exception as e:
            return {"success": False, "error": str(e), "updated": updated}

    @server.tool(
        name="bale_revoke_group_link",
        description="[Groups & Channels] Revoke the current invite link and generate a new one.",
    )
    async def bale_revoke_group_link(group_id: int) -> Dict[str, Any]:
        """
        Revokes and regenerates the group invite link.

        Args:
            group_id: Target group ID.
        """
        client = await session_manager.get_client()
        try:
            url = await client.revoke_group_link(chat_id=group_id)
            return {"success": True, "url": str(url)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_admin",
        description="[Groups & Channels] Promote/demote a group admin or transfer group ownership.",
    )
    async def bale_manage_admin(
        group_id: int,
        user_id: int,
        action: str = "promote",
        admin_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Manages admin roles in a group/channel.

        Args:
            group_id: Group or channel ID.
            user_id: Target user ID.
            action: 'promote', 'demote', or 'transfer_owner'.
            admin_name: Optional custom admin title when promoting.
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "promote":
                res = await client.make_user_admin(
                    chat_id=group_id, user_id=user_id, admin_name=admin_name
                )
            elif act == "demote":
                res = await client.remove_admin(chat_id=group_id, user_id=user_id)
            elif act == "transfer_owner":
                res = await client.transfer_group_ownership(chat_id=group_id, user_id=user_id)
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_moderate_member",
        description="[Groups & Channels] Kick a user, unban a user, or list banned users in a group.",
    )
    async def bale_moderate_member(
        group_id: int,
        action: str = "list_banned",
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Moderates group members.

        Args:
            group_id: Target group ID.
            action: 'kick', 'unban', or 'list_banned'.
            user_id: Target user ID (required for 'kick' and 'unban').
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "list_banned":
                res = await client.get_banned_users(chat_id=group_id)
                return {"success": True, "banned": [serialize_entity(x) for x in res]}
            if user_id is None:
                return {"success": False, "error": "user_id is required for kick/unban."}
            if act == "kick":
                res = await client.kick_user(chat_id=group_id, user_id=user_id)
            elif act == "unban":
                res = await client.unban_user(chat_id=group_id, user_id=user_id)
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
            return {"success": True, "action": act, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_topics",
        description="[Groups & Channels] List or create discussion topics in a group/channel.",
    )
    async def bale_manage_topics(
        group_id: int,
        action: str = "list",
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Lists or creates topics.

        Args:
            group_id: Target group or channel ID.
            action: 'list' or 'create'.
            title: Topic title when action='create'.
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "create":
                if not title:
                    return {"success": False, "error": "title is required when action='create'."}
                res = await client.create_topic(chat_id=group_id, title=title)
            else:
                res = await client.get_topics(peer={"1": 2, "2": group_id})
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_manage_folders",
        description="[Groups & Channels] List dialog folders or create a new folder.",
    )
    async def bale_manage_folders(
        action: str = "list",
        name: Optional[str] = None,
        peer_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        Lists or creates chat folders.

        Args:
            action: 'list' or 'create'.
            name: Folder name when action='create'.
            peer_ids: Optional list of peer IDs to include in the new folder.
        """
        client = await session_manager.get_client()
        act = action.strip().lower()
        try:
            if act == "create":
                if not name:
                    return {"success": False, "error": "name is required when action='create'."}
                peers = [{"1": 1, "2": pid} for pid in (peer_ids or [])]
                res = await client.create_folder(name=name, peers=peers)
            else:
                res = await client.load_folders()
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}
