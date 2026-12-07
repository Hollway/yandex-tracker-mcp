"""TRACKER_AUTH_PASSTHROUGH answers HTTP 401 for a token Tracker would not take."""

import os
import re
from pathlib import Path

import pytest
from aiohttp import ClientConnectionError
from aioresponses import aioresponses
from starlette.testclient import TestClient

from mcp_tracker.mcp.passthrough import TrackerTokenVerifier
from mcp_tracker.mcp.server import create_mcp_server
from mcp_tracker.settings import Settings

MYSELF = "https://api.tracker.yandex.net/v3/myself"
ENV_PREFIXES = ("TRACKER_", "OAUTH_", "MCP_", "TRANSPORT", "TOOLS_CACHE_")


def make_verifier(
    *,
    org_id: str | None = "org-1",
    cloud_org_id: str | None = None,
    token_type: str | None = None,
    ttl: float | None = None,
) -> TrackerTokenVerifier:
    return TrackerTokenVerifier(
        base_url="https://api.tracker.yandex.net",
        org_id=org_id,
        cloud_org_id=cloud_org_id,
        token_type=token_type,
        ttl=ttl,
    )


def sent_headers(m: aioresponses) -> dict[str, str]:
    [calls] = m.requests.values()
    return dict(calls[-1].kwargs["headers"])


class TestTrackerTokenVerifier:
    async def test_accepted_token_carries_login(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "user@example.com"})
            access = await verifier.verify_token("t1.iam")

        assert access is not None
        assert access.token == "t1.iam"
        assert access.client_id == "user@example.com"

    async def test_iam_token_is_checked_as_bearer_with_org(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "u"})
            await verifier.verify_token("t1.iam")
            headers = sent_headers(m)

        assert headers["Authorization"] == "Bearer t1.iam"
        assert headers["X-Org-ID"] == "org-1"

    async def test_oauth_token_is_checked_as_oauth_with_cloud_org(self) -> None:
        verifier = make_verifier(org_id=None, cloud_org_id="cloud-1")
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "u"})
            await verifier.verify_token("y0_oauth")
            headers = sent_headers(m)

        assert headers["Authorization"] == "OAuth y0_oauth"
        assert headers["X-Cloud-Org-ID"] == "cloud-1"

    @pytest.mark.parametrize("status", [401, 403])
    async def test_token_tracker_rejects_is_refused(self, status: int) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=status)
            assert await verifier.verify_token("t1.expired") is None

    async def test_accepted_token_is_not_asked_again_within_ttl(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "u"})
            assert await verifier.verify_token("t1.iam") is not None
            # no second response is registered: a second request would fail
            assert await verifier.verify_token("t1.iam") is not None

    async def test_token_is_asked_again_after_ttl(self, mocker) -> None:
        verifier = make_verifier(ttl=60)
        clock = mocker.patch(
            "mcp_tracker.mcp.passthrough.time.monotonic", return_value=1000.0
        )
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "u"})
            assert await verifier.verify_token("t1.iam") is not None
            clock.return_value = 1061.0
            m.get(MYSELF, status=401)
            assert await verifier.verify_token("t1.iam") is None

    async def test_rejected_token_is_not_cached(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=401)
            m.get(MYSELF, status=200, payload={"login": "u"})
            assert await verifier.verify_token("t1.x") is None
            assert await verifier.verify_token("t1.x") is not None

    async def test_tracker_error_lets_request_through(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, status=503)
            assert await verifier.verify_token("t1.iam") is not None

    async def test_network_error_lets_request_through(self) -> None:
        verifier = make_verifier()
        with aioresponses() as m:
            m.get(MYSELF, exception=ClientConnectionError("down"))
            assert await verifier.verify_token("t1.iam") is not None

    async def test_without_org_token_is_accepted_unchecked(self) -> None:
        verifier = make_verifier(org_id=None, cloud_org_id=None)
        with aioresponses() as m:
            assert await verifier.verify_token("t1.iam") is not None
            assert not m.requests

    async def test_configured_token_type_wins(self) -> None:
        verifier = make_verifier(token_type="OAuth")
        with aioresponses() as m:
            m.get(MYSELF, status=200, payload={"login": "u"})
            await verifier.verify_token("t1.iam")
            headers = sent_headers(m)

        assert headers["Authorization"] == "OAuth t1.iam"


class TestPassthroughServerHttp:
    @pytest.fixture(autouse=True)
    def clean_environment(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.chdir(tmp_path)
        for name in [name for name in os.environ if name.startswith(ENV_PREFIXES)]:
            monkeypatch.delenv(name)

    @pytest.fixture
    def client(self):
        settings = Settings(
            tracker_auth_passthrough=True,
            transport="streamable-http",
            tracker_org_id="org-1",
        )
        app = create_mcp_server(settings).streamable_http_app(
            stateless_http=True, json_response=True
        )
        with TestClient(app, base_url="http://localhost:8000") as client:
            yield client

    def post_initialize(self, client: TestClient, headers: dict[str, str]):
        return client.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                **headers,
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "0"},
                },
            },
        )

    def test_request_without_token_gets_401(self, client: TestClient) -> None:
        response = self.post_initialize(client, {})

        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"].startswith("Bearer")
        # no authorization server advertised: the client must not start OAuth
        assert "resource_metadata" not in response.headers["WWW-Authenticate"]

    def test_token_tracker_rejects_gets_401(self, client: TestClient) -> None:
        with aioresponses(passthrough=["http://localhost:8000"]) as m:
            m.get(MYSELF, status=401)
            response = self.post_initialize(
                client, {"Authorization": "Bearer t1.expired"}
            )

        assert response.status_code == 401

    def test_accepted_token_reaches_the_server(self, client: TestClient) -> None:
        with aioresponses(passthrough=["http://localhost:8000"]) as m:
            m.get(MYSELF, status=200, payload={"login": "user@example.com"})
            response = self.post_initialize(client, {"Authorization": "Bearer t1.ok"})

        assert response.status_code == 200
        assert re.search(r"Yandex Tracker MCP Server", response.text)

    def test_no_oauth_metadata_is_served(self, client: TestClient) -> None:
        assert client.get("/.well-known/oauth-protected-resource").status_code == 404
        assert client.get("/.well-known/oauth-authorization-server").status_code == 404
