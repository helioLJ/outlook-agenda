"""Authentication helpers built on top of MSAL device flow."""

from __future__ import annotations

import os
import time
from typing import Final

import msal
from rich.console import Console

from .config import AppPaths, get_app_paths
from .i18n import message
from .models import Language

AUTHORITY: Final[str] = "https://login.microsoftonline.com/common"
SCOPES: Final[tuple[str, ...]] = ("Calendars.Read", "Calendars.Read.Shared")
DEVICE_LOGIN_URL: Final[str] = "https://microsoft.com/devicelogin"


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

    if os.environ.get("OUTLOOK_AGENDA_INTERACTIVE") == "1":
        try:
            result = app.acquire_token_interactive(list(SCOPES), timeout=300)
        except Exception:
            result = None
        if result and "access_token" in result:
            if cache.has_state_changed:
                active_paths.token_cache_file.write_text(cache.serialize(), encoding="utf-8")
            return str(result["access_token"])
        if result and "error" in result:
            details = result.get("error_description") or result.get("error") or str(result)
            if "redirect_uri" in str(details).lower():
                raise AuthError(
                    "Interactive browser login requires the app registration to include "
                    "`http://localhost` as a `Mobile and desktop applications` redirect URI. "
                    f"Original error: {details}"
                )

    flow = app.initiate_device_flow(scopes=list(SCOPES))
    if "user_code" not in flow:
        details = flow.get("error_description") or flow.get("error") or str(flow)
        raise AuthError(f"Failed to start the device authorization flow: {details}")

    # MSAL's polling loop uses flow["expires_at"], but some device-flow
    # responses only include expires_in. Populate it defensively so the CLI
    # keeps polling until the user finishes the browser authorization step.
    if "expires_at" not in flow and "expires_in" in flow:
        try:
            flow["expires_at"] = time.time() + int(flow["expires_in"])
        except (TypeError, ValueError):
            pass

    verification_uri = str(flow.get("verification_uri", "")).strip() or DEVICE_LOGIN_URL
    if verification_uri == "https://login.microsoft.com/device":
        verification_uri = DEVICE_LOGIN_URL

    console.print(message("open_browser", language))
    console.print(verification_uri)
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
