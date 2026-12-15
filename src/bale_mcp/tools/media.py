"""
Media and file transfer tools for Bale MCP Server.
"""

from pathlib import Path
from typing import Any, Dict, Optional
from mcp.server.mcpserver import MCPServer
from aiobale.types import InfoMessage, Peer, IntValue
from bale_mcp.session_manager import session_manager
from bale_mcp.utils import resolve_chat_type, format_message_summary, serialize_entity


def register_media_tools(server: MCPServer) -> None:
    """Registers media upload, download, and file URL tools on the MCP server."""

    @server.tool(
        name="bale_send_media",
        description="[Media & Files] Upload and send a photo, document, video, voice, audio, or GIF file to a chat.",
    )
    async def bale_send_media(
        chat_id: int,
        file_path: str,
        media_type: str = "document",
        chat_type: str = "private",
        caption: Optional[str] = None,
        reply_to_message_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Uploads and sends a local file to a Bale chat.

        Args:
            chat_id: Target user, group, or channel ID.
            file_path: Absolute path to the local file to send.
            media_type: One of 'photo', 'document', 'video', 'voice', 'audio', 'gif' (default 'document').
            chat_type: Chat type ('private', 'group', 'channel'). Default is 'private'.
            caption: Optional caption text.
            reply_to_message_id: Optional message ID to reply to.
        """
        path = Path(file_path).expanduser()
        if not path.exists() or not path.is_file():
            return {"success": False, "error": f"File not found: {file_path}"}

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

        kind = media_type.strip().lower()
        sender_map = {
            "photo": client.send_photo,
            "image": client.send_photo,
            "document": client.send_document,
            "file": client.send_document,
            "video": client.send_video,
            "voice": client.send_voice,
            "audio": client.send_audio,
            "gif": client.send_gif,
        }
        sender = sender_map.get(kind, client.send_document)

        try:
            kwargs: Dict[str, Any] = {
                "file": str(path),
                "chat_id": chat_id,
                "chat_type": resolved_type,
                "reply_to": reply_to_obj,
            }
            if kind not in ("voice",):
                kwargs["caption"] = caption
            res = await sender(**kwargs)
            return {"success": True, "message": format_message_summary(res)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_get_file_url",
        description="[Media & Files] Get a temporary CDN download URL for a Bale file using file_id and access_hash.",
    )
    async def bale_get_file_url(
        file_id: int,
        access_hash: int,
    ) -> Dict[str, Any]:
        """
        Resolves a downloadable URL for a Bale file.

        Args:
            file_id: Unique file ID from a message's document/photo.
            access_hash: File access hash.
        """
        client = await session_manager.get_client()
        try:
            file_url = await client.get_file(file_id=file_id, access_hash=access_hash)
            return {"success": True, "file": serialize_entity(file_url)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @server.tool(
        name="bale_download_file",
        description="[Media & Files] Download a Bale file by file_id and access_hash to a local path.",
    )
    async def bale_download_file(
        file_id: int,
        access_hash: int,
        output_path: str,
    ) -> Dict[str, Any]:
        """
        Downloads a Bale file to disk.

        Args:
            file_id: Unique file ID.
            access_hash: File access hash.
            output_path: Destination local file path.
        """
        client = await session_manager.get_client()
        dest = Path(output_path).expanduser()
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            await client.download_file(
                file_id=file_id,
                access_hash=access_hash,
                destination=str(dest),
            )
            return {
                "success": True,
                "output_path": str(dest),
                "size": dest.stat().st_size if dest.exists() else 0,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
