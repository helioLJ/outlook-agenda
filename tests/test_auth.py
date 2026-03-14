"""Tests for authentication error handling."""

from __future__ import annotations

import tempfile
import time
import unittest
import os
from pathlib import Path
from unittest.mock import patch

from rich.console import Console

from outlook_agenda.auth import AuthError, get_token
from outlook_agenda.config import get_app_paths


class _MsalAppStub:
    """MSAL public client stub for device-flow tests."""

    def __init__(self, flow: dict[str, object]) -> None:
        self._flow = flow

    def get_accounts(self) -> list[object]:
        """Return an empty account list to force device flow."""
        return []

    def acquire_token_silent(self, scopes: list[str], account: object | None = None) -> None:
        """Unused in this stub."""
        del scopes, account
        return None

    def acquire_token_interactive(self, scopes: list[str], timeout: int = 300) -> None:
        """Unused in this stub."""
        del scopes, timeout
        return None

    def initiate_device_flow(self, scopes: list[str]) -> dict[str, object]:
        """Return the configured device-flow response."""
        del scopes
        return self._flow

    def acquire_token_by_device_flow(self, flow: dict[str, object]) -> dict[str, object]:
        """Return a successful token response."""
        self._flow = flow
        return {"access_token": "token"}


class AuthTests(unittest.TestCase):
    """Verify authentication failure messaging."""

    def test_device_flow_error_preserves_provider_details(self) -> None:
        flow = {"error": "invalid_client", "error_description": "AADSTS70002 example"}

        with tempfile.TemporaryDirectory() as tmp_dir:
            paths = get_app_paths(Path(tmp_dir))
            with patch("outlook_agenda.auth.msal.PublicClientApplication", return_value=_MsalAppStub(flow)):
                with self.assertRaises(AuthError) as context:
                    get_token("client-id", Console(record=True), "en", paths)

        self.assertIn("AADSTS70002", str(context.exception))

    def test_device_flow_populates_expires_at_from_expires_in(self) -> None:
        flow = {
            "user_code": "ABCD-EFGH",
            "verification_uri": "https://microsoft.com/devicelogin",
            "expires_in": 900,
        }
        app_stub = _MsalAppStub(flow)

        with tempfile.TemporaryDirectory() as tmp_dir:
            paths = get_app_paths(Path(tmp_dir))
            with patch("outlook_agenda.auth.msal.PublicClientApplication", return_value=app_stub):
                token = get_token("client-id", Console(record=True), "en", paths)

        self.assertEqual(token, "token")
        self.assertIn("expires_at", app_stub._flow)
        self.assertGreater(float(app_stub._flow["expires_at"]), time.time())

    def test_interactive_redirect_uri_error_gets_actionable_message(self) -> None:
        class _InteractiveRedirectUriStub(_MsalAppStub):
            def acquire_token_interactive(self, scopes: list[str], timeout: int = 300) -> dict[str, object]:
                del scopes, timeout
                return {
                    "error": "invalid_request",
                    "error_description": "redirect_uri is not valid",
                }

        with tempfile.TemporaryDirectory() as tmp_dir:
            paths = get_app_paths(Path(tmp_dir))
            with patch.dict(os.environ, {"OUTLOOK_AGENDA_INTERACTIVE": "1"}):
                with patch(
                    "outlook_agenda.auth.msal.PublicClientApplication",
                    return_value=_InteractiveRedirectUriStub({"user_code": "unused"}),
                ):
                    with self.assertRaises(AuthError) as context:
                        get_token("client-id", Console(record=True), "en", paths)

        self.assertIn("http://localhost", str(context.exception))
