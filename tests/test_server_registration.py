"""
Tests for MCP Server tool registration.
"""

import pytest
from bale_mcp.server import create_server


@pytest.mark.asyncio
async def test_all_tools_registered():
    server = create_server()
    tools = await server.list_tools()

    tool_names = {t.name for t in tools}

    expected_tools = {
        # Auth & Sessions
        "bale_list_sessions",
        "bale_connect_session",
        "bale_get_me",
        "bale_auth_request_code",
        "bale_auth_verify_code",
        "bale_auth_verify_password",
        "bale_disconnect",
        "bale_get_auth_sessions",
        "bale_terminate_session",
        "bale_update_profile",
        "bale_check_username",
        # Messaging & Search
        "bale_get_dialogs",
        "bale_search_dialogs",
        "bale_get_chat_history",
        "bale_send_message",
        "bale_edit_message",
        "bale_edit_media_caption",
        "bale_batch_edit_messages",
        "bale_delete_message",
        "bale_forward_message",
        "bale_mark_chat_read",
        "bale_pin_message",
        "bale_unpin_message",
        "bale_get_pinned_messages",
        "bale_search_content",
        "bale_manage_chat",
        "bale_manage_dialog_state",
        "bale_get_link_preview",
        "bale_manage_scheduled",
        # Media & Files
        "bale_send_media",
        "bale_get_file_url",
        "bale_download_file",
        # Contacts & Users
        "bale_get_contacts",
        "bale_search_user",
        "bale_get_user_info",
        "bale_import_contacts",
        "bale_block_user",
        "bale_unblock_user",
        "bale_get_blocked_users",
        "bale_manage_contact",
        "bale_edit_user_local_name",
        "bale_search_contact",
        "bale_load_avatars",
        # Groups & Channels
        "bale_get_group_info",
        "bale_get_group_members",
        "bale_create_group",
        "bale_invite_to_group",
        "bale_get_group_invite_url",
        "bale_leave_group",
        "bale_join_chat",
        "bale_get_group_preview",
        "bale_edit_group_info",
        "bale_revoke_group_link",
        "bale_manage_admin",
        "bale_moderate_member",
        "bale_manage_topics",
        "bale_manage_folders",
        # Engagement & Extras
        "bale_send_reaction",
        "bale_remove_reaction",
        "bale_send_typing",
        "bale_get_message_reactions",
        "bale_get_message_views",
        "bale_set_online",
        "bale_manage_poll",
        "bale_manage_stories",
        "bale_manage_upvote",
        "bale_get_wallet",
    }

    assert expected_tools.issubset(tool_names), f"Missing tools: {expected_tools - tool_names}"
    assert len(tools) == len(expected_tools)

    for t in tools:
        assert t.description, f"Tool {t.name} is missing a description!"
