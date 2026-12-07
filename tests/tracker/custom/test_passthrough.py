"""A server that only forwards each caller's own token, and how it sends it."""

import os
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from mcp_tracker.settings import Settings
from mcp_tracker.tracker.custom.client import TrackerClient, default_token_type
from mcp_tracker.tracker.custom.errors import TrackerAuthConfigError
from mcp_tracker.tracker.proto.common import YandexAuth

ENV_PREFIXES = ("TRACKER_", "OAUTH_", "MCP_", "TRANSPORT", "TOOLS_CACHE_")


class TestDefaultTokenType:
    def test_iam_token_is_bearer(self) -> None:
        assert default_token_type("t1.9euelZqXk5qQ") == "Bearer"

    def test_yandex_oauth_token_is_oauth(self) -> None:
        assert default_token_type("y0__wgBEMXv") == "OAuth"

    def test_anything_else_is_oauth(self) -> None:
        assert default_token_type("some-token") == "OAuth"


class TestTokenTypeInHeaders:
    async def test_forwarded_iam_token_goes_as_bearer(self) -> None:
        client = TrackerClient(token=None, org_id="org")
        try:
            headers = await client._build_headers(YandexAuth(token="t1.iam"))
        finally:
            await client.close()

        assert headers["Authorization"] == "Bearer t1.iam"

    async def test_forwarded_oauth_token_goes_as_oauth(self) -> None:
        client = TrackerClient(token=None, org_id="org")
        try:
            headers = await client._build_headers(YandexAuth(token="y0_oauth"))
        finally:
            await client.close()

        assert headers["Authorization"] == "OAuth y0_oauth"

    async def test_configured_type_wins_over_prefix(self) -> None:
        client = TrackerClient(token=None, token_type="OAuth", org_id="org")
        try:
            headers = await client._build_headers(YandexAuth(token="t1.iam"))
        finally:
            await client.close()

        assert headers["Authorization"] == "OAuth t1.iam"

    async def test_static_iam_token_in_tracker_token_goes_as_bearer(self) -> None:
        client = TrackerClient(token="t1.static", org_id="org")
        try:
            headers = await client._build_headers()
        finally:
            await client.close()

        assert headers["Authorization"] == "Bearer t1.static"

    async def test_request_without_token_and_no_server_credentials_fails(
        self,
    ) -> None:
        client = TrackerClient(token=None, org_id="org")
        try:
            with pytest.raises(TrackerAuthConfigError):
                await client._build_headers(YandexAuth(token=None))
        finally:
            await client.close()


class TestPassthroughSettings:
    @pytest.fixture(autouse=True)
    def clean_environment(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Keep the developer's own environment and `.env` out of these tests."""
        monkeypatch.chdir(tmp_path)
        for name in [name for name in os.environ if name.startswith(ENV_PREFIXES)]:
            monkeypatch.delenv(name)

    def load(self, **overrides: Any) -> Settings:
        values: dict[str, Any] = {
            "tracker_auth_passthrough": True,
            "transport": "streamable-http",
            "tracker_org_id": "org",
        }
        values.update(overrides)
        return Settings(**values)

    def test_starts_without_any_credentials(self) -> None:
        settings = self.load()

        assert settings.tracker_auth_passthrough is True
        assert settings.tracker_token is None

    def test_sse_transport_is_allowed(self) -> None:
        assert self.load(transport="sse").tracker_auth_passthrough is True

    def test_read_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TRACKER_AUTH_PASSTHROUGH", "true")
        monkeypatch.setenv("TRANSPORT", "streamable-http")

        assert Settings().tracker_auth_passthrough is True

    def test_stdio_is_refused(self) -> None:
        with pytest.raises(ValidationError, match="HTTP transport"):
            self.load(transport="stdio")

    def test_oauth_mode_is_refused(self) -> None:
        with pytest.raises(ValidationError, match="OAUTH_ENABLED"):
            self.load(
                oauth_enabled=True,
                oauth_client_id="id",
                oauth_client_secret="secret",
                mcp_server_public_url="https://mcp.example.com",
            )

    @pytest.mark.parametrize(
        ("field", "value", "name"),
        [
            ("tracker_token", "y0_server", "TRACKER_TOKEN"),
            ("tracker_iam_token", "t1.server", "TRACKER_IAM_TOKEN"),
            (
                "tracker_iam_token_command",
                "yc iam create-token",
                "TRACKER_IAM_TOKEN_COMMAND",
            ),
            ("tracker_sa_key_id", "key", "TRACKER_SA_KEY_ID"),
        ],
    )
    def test_server_credentials_are_refused(
        self, field: str, value: str, name: str
    ) -> None:
        with pytest.raises(ValidationError, match=name):
            self.load(**{field: value})

    def test_off_by_default_still_needs_credentials(self) -> None:
        with pytest.raises(ValidationError):
            Settings(transport="streamable-http", tracker_org_id="org")
