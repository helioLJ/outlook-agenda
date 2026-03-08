"""Authentication helpers built on top of MSAL device flow."""

from __future__ import annotations

from typing import Final

import msal
from rich.console import Console

from .config import AppPaths, get_app_paths
from .i18n import message
from .models import Language

AUTHORITY: Final[str] = "https://login.microsoftonline.com/common"
SCOPES: Final[tuple[str, ...]] = ("Calendars.Read", "Calendars.Read.Shared")


class AuthError(RuntimeError):
    """Raised when token acquisition fails."""


def get_token(client_id: str, console: Console, language: Language, paths: AppPaths | None = None) -> str:
    """Acquire a Microsoft Graph access token using the device authorization flow."""
    active_paths = paths or get_app_paths()
    active_paths.config_dir.mkdir(parents=True, exist_ok=True)

    cache = msal.SerializableTokenCache()
    if active_paths.token_cache_file.exists():
        cache.deserialize(active_paths.token_cache_file.read_text(encoding="utf-8"))

    app = msal.PublicClientApplication(
        client_id=client_id,
        authority=AUTHORITY,
        token_cache=cache,
    )

    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(list(SCOPES), account=accounts[0])
        if result and "access_token" in result:
            return str(result["access_token"])

    flow = app.initiate_device_flow(scopes=list(SCOPES))
    if "user_code" not in flow:
        details = flow.get("error_description") or flow.get("error") or str(flow)
        raise AuthError(f"Failed to start the device authorization flow: {details}")

    console.print(message("open_browser", language))
    console.print(flow["verification_uri"])
    console.print()
    console.print(message("verification_code", language, code=flow["user_code"]))
    console.print()

    result = app.acquire_token_by_device_flow(flow)
    if "access_token" not in result:
        details = result.get("error_description") or result.get("error") or str(result)
        raise AuthError(f"Failed to acquire an access token: {details}")

    if cache.has_state_changed:
        active_paths.token_cache_file.write_text(cache.serialize(), encoding="utf-8")

    return str(result["access_token"])
