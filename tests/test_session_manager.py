"""
Tests for session manager and session file resolution.
"""

from pathlib import Path
from bale_mcp.session_manager import session_manager
from bale_mcp.config import config


def test_session_manager_list():
    sessions = session_manager.list_sessions()
    assert isinstance(sessions, list)
    # Both active sessions should be discovered
    if sessions:
        first = sessions[0]
        assert "session_name" in first
        assert "file_path" in first


def test_resolve_session_path():
    path = session_manager._resolve_session_path("test_session")
    assert path.name == "test_session.bale"


def test_is_session_closed_android_and_web():
    from types import SimpleNamespace

    # Android transport checks session.connected (no .ws attribute)
    android_open = SimpleNamespace(transport="android", session=SimpleNamespace(connected=True))
    android_closed = SimpleNamespace(transport="android", session=SimpleNamespace(connected=False))
    assert session_manager._is_session_closed(android_open) is False
    assert session_manager._is_session_closed(android_closed) is True

    # Web transport checks ws.closed and _running
    web_open = SimpleNamespace(
        transport="web", session=SimpleNamespace(ws=SimpleNamespace(closed=False), _running=True)
    )
    web_closed = SimpleNamespace(
        transport="web", session=SimpleNamespace(ws=SimpleNamespace(closed=True), _running=True)
    )
    assert session_manager._is_session_closed(web_open) is False
    assert session_manager._is_session_closed(web_closed) is True


def test_build_client_forwards_config(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "TRANSPORT", "android")
    monkeypatch.setattr(config, "USER_AGENT", "Bale-Android/15")
    monkeypatch.setattr(config, "PROXY", "http://127.0.0.1:7897")
    monkeypatch.setattr(config, "RATE_LIMIT", 0.5)

    client = session_manager._build_client(str(tmp_path / "989100000000.bale"))
    assert client.transport == "android"
    assert client.session.user_agent == "Bale-Android/15"
    assert client.session.proxy == "http://127.0.0.1:7897"
    assert client._rate_limit == 0.5
