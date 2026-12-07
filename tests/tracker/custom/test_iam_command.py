import asyncio
import sys

import pytest

from mcp_tracker.settings import Settings
from mcp_tracker.tracker.custom.client import (
    CommandIAMTokenStore,
    IAMTokenCommandError,
    IAMTokenInfo,
    TrackerClient,
)


def python_command(code: str) -> list[str]:
    """A real command for the store to run: this interpreter with `code`."""
    return [sys.executable, "-c", code]


class TestCommandIAMTokenStoreFetch:
    async def test_returns_printed_token(self) -> None:
        store = CommandIAMTokenStore(python_command("print('t1.token')"))

        assert await store.get_iam_token() == "t1.token"

    async def test_takes_last_non_empty_line(self) -> None:
        store = CommandIAMTokenStore(
            python_command("print('notice: new version'); print(); print('t1.last')")
        )

        assert await store.get_iam_token() == "t1.last"

    async def test_stdin_is_empty_so_a_prompt_does_not_hang(self) -> None:
        # A CLI that waits for Enter gets EOF at once instead of the server's stdin.
        store = CommandIAMTokenStore(
            python_command("import sys; sys.stdin.read(); print('t1.after-eof')"),
            timeout=10,
        )

        assert await store.get_iam_token() == "t1.after-eof"

    async def test_nonzero_exit_raises_with_stderr(self) -> None:
        store = CommandIAMTokenStore(
            python_command(
                "import sys; sys.stderr.write('ERROR: session expired'); sys.exit(3)"
            )
        )

        with pytest.raises(IAMTokenCommandError) as exc_info:
            await store.get_iam_token()

        message = str(exc_info.value)
        assert "code 3" in message
        assert "session expired" in message
        assert "yc init" in message

    async def test_empty_output_raises(self) -> None:
        store = CommandIAMTokenStore(python_command("pass"))

        with pytest.raises(IAMTokenCommandError, match="no token"):
            await store.get_iam_token()

    async def test_missing_program_raises(self) -> None:
        store = CommandIAMTokenStore(["C:/no/such/dir/yc-missing.exe", "iam"])

        with pytest.raises(IAMTokenCommandError, match="cannot start"):
            await store.get_iam_token()

    async def test_timeout_kills_command_and_raises(self) -> None:
        store = CommandIAMTokenStore(
            python_command("import time; time.sleep(30)"), timeout=0.5
        )

        with pytest.raises(IAMTokenCommandError, match="timed out"):
            await asyncio.wait_for(store.get_iam_token(), timeout=15)

    async def test_failed_fetch_keeps_no_token(self) -> None:
        store = CommandIAMTokenStore(python_command("import sys; sys.exit(1)"))

        with pytest.raises(IAMTokenCommandError):
            await store.get_iam_token()

        assert store._iam_token is None


class TestCommandIAMTokenStoreCaching:
    def test_empty_command_is_refused(self) -> None:
        with pytest.raises(ValueError):
            CommandIAMTokenStore([])

    def test_defaults(self) -> None:
        store = CommandIAMTokenStore(["yc", "iam", "create-token"])

        assert store._refresh_interval == CommandIAMTokenStore.DEFAULT_REFRESH_INTERVAL
        assert store._retry_interval == CommandIAMTokenStore.DEFAULT_RETRY_INTERVAL
        assert store._timeout == CommandIAMTokenStore.DEFAULT_TIMEOUT
        assert store._iam_token is None
        assert store._refresh_task is None

    async def test_cached_token_is_reused(self, mocker) -> None:
        store = CommandIAMTokenStore(["yc"])
        fetch = mocker.patch.object(
            store, "_fetch_iam_token", return_value=IAMTokenInfo(token="first")
        )

        assert await store.get_iam_token() == "first"
        assert await store.get_iam_token() == "first"
        fetch.assert_called_once()

    async def test_force_refresh_fetches_again(self, mocker) -> None:
        store = CommandIAMTokenStore(["yc"])
        store._iam_token = IAMTokenInfo(token="old")
        mocker.patch.object(
            store, "_fetch_iam_token", return_value=IAMTokenInfo(token="new")
        )

        assert await store.get_iam_token(force_refresh=True) == "new"

    async def test_concurrent_requests_run_command_once(self, mocker) -> None:
        store = CommandIAMTokenStore(["yc"])
        calls = 0

        async def fetch() -> IAMTokenInfo:
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.01)
            return IAMTokenInfo(token=f"token-{calls}")

        mocker.patch.object(store, "_fetch_iam_token", side_effect=fetch)

        tokens = await asyncio.gather(*(store.get_iam_token() for _ in range(3)))

        assert tokens == ["token-1"] * 3
        assert calls == 1

    async def test_refresher_retries_after_error_and_close_stops_it(
        self, mocker
    ) -> None:
        store = CommandIAMTokenStore(["yc"], refresh_interval=0.05, retry_interval=0.01)
        calls = 0
        recovered = asyncio.Event()

        async def get_iam_token(*, force_refresh: bool = False) -> str:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise IAMTokenCommandError("expired")
            recovered.set()
            return "token"

        mocker.patch.object(store, "get_iam_token", side_effect=get_iam_token)
        mocker.patch("mcp_tracker.tracker.custom.client.random.random", return_value=0)

        await store.prepare()
        await asyncio.wait_for(recovered.wait(), timeout=5)

        assert store._refresh_task is not None
        assert not store._refresh_task.done()

        await store.close()
        assert store._refresh_task is not None
        assert store._refresh_task.cancelled()


class TestTrackerClientWithCommand:
    async def test_build_headers_uses_command_token(self) -> None:
        client = TrackerClient(
            token=None,
            iam_token_command=python_command("print('t1.cmd')"),
            cloud_org_id="cloud-org",
        )
        try:
            headers = await client._build_headers()
        finally:
            await client.close()

        assert headers == {
            "Authorization": "Bearer t1.cmd",
            "X-Cloud-Org-ID": "cloud-org",
        }

    async def test_static_oauth_wins_over_command(self, mocker) -> None:
        client = TrackerClient(
            token="oauth-token", iam_token_command=["yc"], org_id="org"
        )
        assert client._command_iam_store is not None
        fetch = mocker.patch.object(client._command_iam_store, "_fetch_iam_token")
        try:
            headers = await client._build_headers()
        finally:
            await client.close()

        assert headers["Authorization"] == "OAuth oauth-token"
        fetch.assert_not_called()

    async def test_no_command_means_no_store(self) -> None:
        client = TrackerClient(token="oauth-token", org_id="org")
        try:
            assert client._command_iam_store is None
        finally:
            await client.close()


class TestSettingsIAMTokenCommand:
    @pytest.fixture(autouse=True)
    def clean_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for name in (
            "TRACKER_TOKEN",
            "TRACKER_IAM_TOKEN",
            "TRACKER_IAM_TOKEN_COMMAND",
            "TRACKER_SA_KEY_ID",
            "TRACKER_SA_SERVICE_ACCOUNT_ID",
            "TRACKER_SA_PRIVATE_KEY",
            "OAUTH_ENABLED",
        ):
            monkeypatch.delenv(name, raising=False)

    def test_command_alone_is_enough_authentication(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            tracker_iam_token_command=r"C:\Tools\yc\yc.exe iam create-token",
        )

        assert settings.iam_token_command_args == [
            r"C:\Tools\yc\yc.exe",
            "iam",
            "create-token",
        ]

    def test_quoted_path_with_spaces(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            tracker_iam_token_command='"C:\\Program Files\\yc\\yc.exe" iam create-token',
        )

        assert settings.iam_token_command_args == [
            "C:\\Program Files\\yc\\yc.exe",
            "iam",
            "create-token",
        ]

    def test_read_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TRACKER_IAM_TOKEN_COMMAND", "yc iam create-token")

        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        assert settings.iam_token_command_args == ["yc", "iam", "create-token"]

    def test_no_authentication_at_all_is_refused(self) -> None:
        with pytest.raises(ValueError, match="tracker_iam_token_command"):
            Settings(_env_file=None)  # type: ignore[call-arg]

    def test_blank_command_is_not_authentication(self) -> None:
        with pytest.raises(ValueError):
            Settings(
                _env_file=None,  # type: ignore[call-arg]
                tracker_iam_token_command="   ",
            )

    def test_unset_command_gives_no_args(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            tracker_token="oauth",
        )

        assert settings.iam_token_command_args is None
