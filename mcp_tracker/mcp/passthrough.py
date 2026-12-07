"""Bearer-token check for TRACKER_AUTH_PASSTHROUGH: HTTP 401 instead of a tool error.

A passthrough server forwards each caller's own token to Tracker. Without this
check a request with no token, or with one Tracker no longer accepts (an IAM
token lives 12 h), would reach the tool and fail inside a successful HTTP
response. A client refreshes its credentials on an HTTP 401 only - Claude Code
re-runs its `headersHelper` and retries - so the failure has to surface there.

Wired into `MCPServer` as its `token_verifier`, which makes the SDK answer
401 with `WWW-Authenticate` for a missing or rejected token and hand the
accepted one to the tools through `get_access_token()`.
"""

import hashlib
import logging
import time

import aiohttp
from mcp.server.auth.provider import AccessToken

from mcp_tracker.tracker.custom.client import default_token_type

logger = logging.getLogger(__name__)


class TrackerTokenVerifier:
    """Accepts a token when Tracker does, asking `GET /v3/myself` at most every
    `ttl` seconds per token.

    Only Tracker's own 401 or 403 rejects a token. Any other failure - Tracker
    down, a timeout - lets the request through: Tracker still checks the token
    on the call itself, and a 401 here would only make the client fetch a new
    token it does not need.
    """

    DEFAULT_TTL: float = 300.0
    TIMEOUT: float = 10.0

    def __init__(
        self,
        *,
        base_url: str,
        org_id: str | None,
        cloud_org_id: str | None,
        token_type: str | None = None,
        ttl: float | None = None,
    ):
        self._url = base_url.rstrip("/") + "/v3/myself"
        self._org_header: tuple[str, str] | None = None
        if org_id:
            self._org_header = ("X-Org-ID", org_id)
        elif cloud_org_id:
            self._org_header = ("X-Cloud-Org-ID", cloud_org_id)
        self._token_type = token_type
        self._ttl = ttl or self.DEFAULT_TTL
        # sha256 of the token -> (login, when Tracker last accepted it)
        self._accepted: dict[str, tuple[str, float]] = {}

    async def verify_token(self, token: str) -> AccessToken | None:
        key = hashlib.sha256(token.encode()).hexdigest()
        now = time.monotonic()
        cached = self._accepted.get(key)
        if cached is not None and now - cached[1] < self._ttl:
            return self._access_token(token, cached[0])

        login = await self._ask_tracker(token)
        if login is None:
            self._accepted.pop(key, None)
            return None

        self._forget_stale(now)
        self._accepted[key] = (login, now)
        return self._access_token(token, login)

    @staticmethod
    def _access_token(token: str, login: str) -> AccessToken:
        return AccessToken(token=token, client_id=login, scopes=[])

    def _forget_stale(self, now: float) -> None:
        stale = [k for k, (_, at) in self._accepted.items() if now - at >= self._ttl]
        for k in stale:
            del self._accepted[k]

    async def _ask_tracker(self, token: str) -> str | None:
        """The login Tracker reports for `token`, None when it rejects the token.

        Without an organization configured there is nothing to ask with (the
        org then comes per request in `?orgId=`): the token is accepted as is.
        """
        if self._org_header is None:
            return ""

        token_type = self._token_type or default_token_type(token)
        headers = {
            "Authorization": f"{token_type} {token}",
            self._org_header[0]: self._org_header[1],
        }
        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.TIMEOUT)
            ) as session:
                async with session.get(self._url, headers=headers) as response:
                    if response.status in (401, 403):
                        logger.info(
                            "Tracker rejected a forwarded token (HTTP %s)",
                            response.status,
                        )
                        return None
                    if response.status != 200:
                        logger.warning(
                            "Token check got HTTP %s from Tracker; letting the "
                            "request through",
                            response.status,
                        )
                        return ""
                    data = await response.json()
        except (aiohttp.ClientError, TimeoutError) as e:
            logger.warning("Token check failed (%s); letting the request through", e)
            return ""

        login = data.get("login") if isinstance(data, dict) else None
        return str(login or "")
