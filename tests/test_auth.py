"""Tests for authentication error handling."""

from __future__ import annotations

import tempfile
import unittest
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

    def initiate_device_flow(self, scopes: list[str]) -> dict[str, object]:
        """Return the configured device-flow response."""
        del scopes
        return self._flow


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
