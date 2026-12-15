"""
Authentication and account management tools for Bale MCP Server.
"""

from typing import Any, Dict, List, Optional
from mcp.server.mcpserver import MCPServer
from bale_mcp.session_manager import session_manager
from bale_mcp.utils import serialize_entity


def register_auth_tools(server: MCPServer) -> None:
    """Registers authentication and account management tools on the MCP server."""

    @server.tool(
        name="bale_list_sessions",
        description="List all available Bale user sessions/accounts stored locally on disk.",
    )
    def bale_list_sessions() -> List[Dict[str, Any]]:
        """
        Retrieves a list of all local session files (.bale) along with user ID, name, username,
        and whether the session is currently active.
        """
        return session_manager.list_sessions()

    @server.tool(
        name="bale_connect_session",
        description="Connect to or switch to a specific Bale user account using session name or phone number.",
    )
    async def bale_connect_session(session_name: str) -> Dict[str, Any]:
        """
        Switches the active client connection to the specified account session.

        Args:
            session_name: Name of the session, phone number (e.g. '989302359914'), or session file path.
        """
        try:
            return await session_manager.connect(session_identifier=session_name)
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_me",
        description="Get profile information and connection status of the currently active Bale account.",
    )
    async def bale_get_me() -> Dict[str, Any]:
        """
        Returns account metadata including user ID, display name, username, and bio for the currently active user.
        """
        try:
            return await session_manager.get_me_summary()
        except Exception as e:
            return {"status": "error", "error": str(e)}

    @server.tool(
        name="bale_auth_request_code",
        description="Initiate interactive phone login by requesting an SMS/Bale verification code for a new account.",
    )
    async def bale_auth_request_code(phone_number: int) -> Dict[str, Any]:
        """
        Sends an authentication code to the specified phone number.

        Args:
            phone_number: Phone number in international format without plus, e.g. 989123456789.
        """
        try:
            return await session_manager.start_phone_auth(phone_number=phone_number)
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_auth_verify_code",
        description="Verify the authentication code received via SMS/Bale to complete login and save session.",
    )
    async def bale_auth_verify_code(
        code: str,
        transaction_hash: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Verifies the code sent during phone authentication.

        Args:
            code: The verification code received via SMS or Bale.
            transaction_hash: Optional transaction hash returned by bale_auth_request_code.
        """
        try:
            return await session_manager.verify_code(code=code, transaction_hash=transaction_hash)
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_auth_verify_password",
        description="Submit Two-Factor Authentication (2FA) cloud password if required during login.",
    )
    async def bale_auth_verify_password(
        password: str,
        transaction_hash: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Submits the 2FA password to complete authentication.

        Args:
            password: The Two-Factor Authentication password.
            transaction_hash: Optional transaction hash from previous authentication step.
        """
        try:
            return await session_manager.verify_password(password=password, transaction_hash=transaction_hash)
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_disconnect",
        description="[Auth & Account] Disconnect the currently active Bale user account.",
    )
    async def bale_disconnect() -> Dict[str, Any]:
        """
        Disconnects the active account session.
        """
        return await session_manager.disconnect()

    @server.tool(
        name="bale_get_auth_sessions",
        description="[Auth & Account] List all active logged-in devices and sessions for the current Bale account.",
    )
    async def bale_get_auth_sessions() -> Dict[str, Any]:
        """Retrieves active auth sessions."""
        client = await session_manager.get_client()
        try:
            res = await client.get_auth_sessions()
            return {"success": True, "sessions": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_terminate_session",
        description="[Auth & Account] Terminate another active device session by its session ID.",
    )
    async def bale_terminate_session(session_id: int) -> Dict[str, Any]:
        """
        Terminates a specific auth session.

        Args:
            session_id: ID of the session to terminate (from bale_get_auth_sessions).
        """
        client = await session_manager.get_client()
        try:
            res = await client.terminate_session(id=session_id)
            return {"success": True, "result": serialize_entity(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_update_profile",
        description="[Auth & Account] Update the active user's display name, @username, or bio/about.",
    )
    async def bale_update_profile(
        name: Optional[str] = None,
        username: Optional[str] = None,
        about: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Updates profile fields (any combination of name, username, about).

        Args:
            name: New display name.
            username: New public @username (without @).
            about: New bio/about text.
        """
        client = await session_manager.get_client()
        updated: Dict[str, Any] = {}
        try:
            if name is not None:
                updated["name"] = serialize_entity(await client.edit_name(name))
            if username is not None:
                updated["username"] = serialize_entity(await client.edit_username(username))
            if about is not None:
                updated["about"] = serialize_entity(await client.edit_about(about))
            return {"success": True, "updated": updated}
        except Exception as e:
            return {"success": False, "error": str(e), "updated": updated}

    @server.tool(
        name="bale_check_username",
        description="[Auth & Account] Check whether a @username is available on Bale.",
    )
    async def bale_check_username(username: str) -> Dict[str, Any]:
        """
        Checks username availability.

        Args:
            username: Username to check (with or without leading @).
        """
        client = await session_manager.get_client()
        try:
            available = await client.check_username(username.lstrip("@"))
            return {"success": True, "username": username.lstrip("@"), "available": available}
        except Exception as e:
            return {"success": False, "error": str(e)}
