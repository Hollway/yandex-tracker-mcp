import shlex
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import AnyHttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        str_strip_whitespace=True,
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 8000
    transport: Literal["stdio", "sse", "streamable-http"] = "stdio"
    tracker_api_base_url: str = "https://api.tracker.yandex.net"
    # Total per-request budget for a Tracker API call. Deep pagination and wide
    # queries are the slow cases; raise this rather than let them time out.
    tracker_api_timeout: float = 10.0
    # Total budget for one attachment upload or download. The per-request budget
    # above also covers transferring the body, so it would fail any sizable file.
    tracker_attachment_timeout: float = 300.0
    tracker_token: str | None = None
    tracker_iam_token: str | None = None
    tracker_cloud_org_id: str | None = None
    tracker_org_id: str | None = None
    # Both queue lists are normalised on load: a set of upper-cased keys, so a
    # check is one hash lookup and the casing of the environment variable stops
    # mattering. See `decode_queue_keys` below.
    tracker_limit_queues: Annotated[set[str] | None, NoDecode] = None
    tracker_read_only: bool = False
    tracker_read_only_queues: Annotated[set[str] | None, NoDecode] = None
    # Project/portfolio/goal tools are opt-in: they add a large tool manifest and
    # are not subject to the queue restrictions (an entity has no single queue).
    tracker_entities_enabled: bool = False
    # Queues whose «Доступ для AI инструментов» setting this server ignores and
    # reads anyway; every other queue that forbids AI tools gets only issue keys.
    tracker_ai_access_ignored_queues: Annotated[set[str] | None, NoDecode] = None
    # `issue_add_attachment` is opt-in and stdio-only: it reads whatever file the
    # server process can read (see `refuse_local_files_on_remote_transports`).
    tracker_file_upload_enabled: bool = False
    # `issue_download_attachment` is opt-in and stdio-only as well: it writes to
    # the server's disk, and the path it returns means nothing to a remote client.
    tracker_attachment_download_enabled: bool = False
    # Bulk changes (up to 10 000 issues at once, irreversible) are opt-in.
    tracker_bulk_enabled: bool = False
    # Registers the workflow write tools (workflow_write.py). Off by default:
    # a workflow is often shared by many queues, and a change to it applies
    # to all of them at once.
    tracker_workflows_write_enabled: bool = False
    # Registers the tools that configure Tracker rather than work its issues:
    # queue administration (permissions, triggers, autoactions, macros, local
    # fields), components, boards and their columns, absences, templates, and
    # the workflow reads. Off by default to keep the tool manifest small.
    tracker_admin_enabled: bool = False
    # Where downloads go; `None` means `<system temp>/yandex-tracker-mcp/attachments`
    # (see `attachments_dir`). Files are kept - a later download of the same
    # attachment reuses them.
    tracker_attachments_dir: str | None = None
    # Larger attachments are refused before the download starts. Tracker itself
    # accepts up to 1024 MB, which an agent has no use for.
    tracker_max_attachment_bytes: int = 50 * 1024 * 1024
    # URL prefixes `issue_add_attachment_from_url` / `attachment_create_from_url`
    # may fetch from; none (the default) leaves both tools unregistered. Unlike
    # the local-file flag this is safe on any transport: the server fetches only
    # what the operator listed. See `decode_url_prefixes`.
    tracker_attachment_url_prefixes: Annotated[list[str] | None, NoDecode] = None

    tracker_sa_key_id: str | None = None
    tracker_sa_service_account_id: str | None = None
    tracker_sa_private_key: str | None = None

    # A command that prints an IAM token, run at start and then hourly - e.g.
    # `C:\Tools\yc\yc.exe iam create-token`. For users of an Identity Hub user
    # pool or a federation, whom Tracker refuses OAuth tokens. Split like a
    # command line; quote a path with spaces. See `iam_token_command_args`.
    tracker_iam_token_command: str | None = None

    # HTTP transports only: the server holds no credentials of its own and
    # calls Tracker with each request's `Authorization: Bearer <token>` - an
    # IAM token (`yc iam create-token`, e.g. from a Claude Code
    # `headersHelper`) or a Yandex OAuth token. A request without one fails
    # rather than borrowing someone else's identity, so this excludes
    # TRACKER_TOKEN / TRACKER_IAM_TOKEN / TRACKER_IAM_TOKEN_COMMAND /
    # TRACKER_SA_* and OAUTH_ENABLED. See `validate_settings`.
    tracker_auth_passthrough: bool = False

    redis_endpoint: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str | None = None
    redis_pool_max_size: int = 10

    tools_cache_enabled: bool = False
    tools_cache_redis_ttl: int | None = 3600

    oauth_enabled: bool = False
    oauth_store: Literal["redis", "memory"] = "memory"
    oauth_server_url: AnyHttpUrl = AnyHttpUrl("https://oauth.yandex.ru")
    oauth_use_scopes: bool = True
    oauth_client_id: str | None = None
    oauth_client_secret: str | None = None
    oauth_token_type: Literal["Bearer", "OAuth"] | None = None
    mcp_server_public_url: AnyHttpUrl | None = None
    # Comma-separated base64-encoded 32-byte keys for OAuth token encryption
    # First key encrypts, all keys decrypt (enables key rotation)
    oauth_encryption_keys: str | None = None

    @model_validator(mode="after")
    def validate_settings(self):
        if self.tracker_auth_passthrough:
            self._validate_passthrough()
            return self

        if self.oauth_enabled:
            if not self.oauth_client_id or not self.oauth_client_secret:
                raise ValueError(
                    "client_id and client_secret must be set when oauth_enabled is True"
                )
            if not self.oauth_server_url:
                raise ValueError(
                    "auth_server_url must be set when oauth_enabled is True"
                )
            if not self.mcp_server_public_url:
                raise ValueError("server_url must be set when oauth_enabled is True")

        else:
            if (
                not self.tracker_token
                and not self.tracker_iam_token
                and not self.iam_token_command_args
            ):
                if self.tracker_sa_key_id is None:
                    raise ValueError(
                        "tracker_token or tracker_iam_token or tracker_iam_token_command or tracker_sa_* must be set when oauth_enabled is False"
                    )
                else:
                    if (
                        self.tracker_sa_service_account_id is None
                        or self.tracker_sa_private_key is None
                    ):
                        raise ValueError(
                            "tracker_sa_key_id, tracker_sa_service_account_id and tracker_sa_private_key must be set when configuring service account access"
                        )

        return self

    def _validate_passthrough(self) -> None:
        """Refuse what would let a passthrough server act as someone else.

        The point of the mode is that every Tracker call carries the caller's
        own token. Server-wide credentials would be used for a request that
        sent none - every such caller would then act as that one account - and
        MCP OAuth would supply tokens of its own; over stdio there are no
        request headers at all.
        """
        if self.transport == "stdio":
            raise ValueError(
                "TRACKER_AUTH_PASSTHROUGH=true needs an HTTP transport "
                "(TRANSPORT=streamable-http or sse): over stdio there are no "
                "request headers to take the token from"
            )
        if self.oauth_enabled:
            raise ValueError(
                "TRACKER_AUTH_PASSTHROUGH and OAUTH_ENABLED are alternatives: "
                "set only one of them"
            )
        own = {
            "TRACKER_TOKEN": self.tracker_token,
            "TRACKER_IAM_TOKEN": self.tracker_iam_token,
            "TRACKER_IAM_TOKEN_COMMAND": self.iam_token_command_args,
            "TRACKER_SA_KEY_ID": self.tracker_sa_key_id,
        }
        set_names = [name for name, value in own.items() if value]
        if set_names:
            raise ValueError(
                f"TRACKER_AUTH_PASSTHROUGH=true excludes {', '.join(set_names)}: "
                "a request without its own token would act as that account"
            )

    @model_validator(mode="after")
    def refuse_local_files_on_remote_transports(self):
        """Allow the tools that touch the server's disk only on a local, single-user
        server.

        `issue_add_attachment` uploads any file the server process can read, by a
        path the client chooses. Over stdio that client is the user on their own
        machine; on a networked or OAuth-fronted server it is anyone who can reach
        it - or a prompt injected into issue text - reading `/proc/self/environ`,
        `.env` or `~/.ssh/*` off the host into an issue. `issue_download_attachment`
        is less dangerous but no more useful there: it fills the host's disk and
        returns a path the remote client cannot open. Refused at load, so a
        misconfigured server does not start rather than starts exposed.
        """
        if self.transport == "stdio" and not self.oauth_enabled:
            return self

        flags = {
            "TRACKER_FILE_UPLOAD_ENABLED": self.tracker_file_upload_enabled,
            "TRACKER_ATTACHMENT_DOWNLOAD_ENABLED": (
                self.tracker_attachment_download_enabled
            ),
        }
        enabled = [name for name, value in flags.items() if value]
        if enabled:
            raise ValueError(
                f"{' and '.join(f'{name}=true' for name in enabled)} "
                f"{'is' if len(enabled) == 1 else 'are'} only allowed with "
                "TRANSPORT=stdio and OAUTH_ENABLED=false (got "
                f"TRANSPORT={self.transport}, OAUTH_ENABLED={str(self.oauth_enabled).lower()}): "
                "the attachment tools read and write the server's own disk, so on a "
                "networked server a client could upload the host's secrets "
                "(.env, ~/.ssh, /proc/self/environ) to an issue."
            )

        return self

    @property
    def iam_token_command_args(self) -> list[str] | None:
        """`TRACKER_IAM_TOKEN_COMMAND` split into the program and its arguments.

        Split the Windows way (`posix=False`), so a backslash in a path stays a
        backslash; the quotes around a quoted part are then dropped by hand,
        since that mode keeps them.
        """
        if not self.tracker_iam_token_command:
            return None
        args = [
            part[1:-1]
            if len(part) >= 2 and part[0] in "\"'" and part[-1] == part[0]
            else part
            for part in shlex.split(self.tracker_iam_token_command, posix=False)
        ]
        return args or None

    @property
    def attachments_dir(self) -> Path:
        """The directory `issue_download_attachment` saves into."""
        if self.tracker_attachments_dir:
            return Path(self.tracker_attachments_dir).expanduser().resolve()
        return Path(tempfile.gettempdir()) / "yandex-tracker-mcp" / "attachments"

    @field_validator(
        "tracker_limit_queues",
        "tracker_read_only_queues",
        "tracker_ai_access_ignored_queues",
        mode="before",
    )
    @classmethod
    def decode_queue_keys(cls, v: Any) -> set[str] | None:
        """Parse a queue allow-list into a set of upper-cased keys.

        Upper-casing here rather than at every comparison is what makes the
        casing of the environment variable irrelevant: Tracker's queue keys are
        upper-case but the variable is written by hand, and comparing both sides
        as spelled turned a mis-cased entry into a silently wrong policy rather
        than an error (`TRACKER_LIMIT_QUEUES=dev` locked out `DEV` along with
        every other queue). A set also keeps the check a hash lookup, so a long
        allow-list costs a listing tool nothing per row.
        """
        if v is None:
            return None

        if isinstance(v, str):
            keys: Iterable[str] = v.split(",")
        elif isinstance(v, (list, set, tuple, frozenset)):
            keys = v
        else:
            raise TypeError(f"Expected str, list, set or None, got {type(v)}")

        return {key.strip().upper() for key in keys if key.strip()}

    @field_validator("tracker_attachment_url_prefixes", mode="before")
    @classmethod
    def decode_url_prefixes(cls, v: Any) -> list[str] | None:
        """Parse the comma-separated URL prefixes the upload-by-URL tools may
        fetch from.

        Each must be `https://`, and one that names only a host gets the `/`
        after it: compared as a plain string prefix, `https://files.example.com`
        would also let through `https://files.example.com.attacker.net/`.
        """
        if v is None:
            return None
        if isinstance(v, str):
            raw: Iterable[str] = v.split(",")
        elif isinstance(v, (list, set, tuple, frozenset)):
            raw = v
        else:
            raise TypeError(f"Expected str, list or None, got {type(v)}")

        prefixes = []
        for item in raw:
            prefix = item.strip()
            if not prefix:
                continue
            if not prefix.lower().startswith("https://"):
                raise ValueError(
                    f"TRACKER_ATTACHMENT_URL_PREFIXES: `{prefix}` is not an https:// URL"
                )
            if "/" not in prefix[len("https://") :]:
                prefix += "/"
            prefixes.append(prefix)
        return prefixes or None

    def cache_kwargs(self) -> dict[str, Any]:
        # Imported here rather than at the top: aiocache pulls in redis, which
        # every server start paid for while only TOOLS_CACHE_ENABLED uses it.
        from aiocache import Cache
        from aiocache.serializers import PickleSerializer

        return {
            "cache": Cache.REDIS,
            "endpoint": self.redis_endpoint,
            "port": self.redis_port,
            "db": self.redis_db,
            "password": self.redis_password,
            "pool_max_size": self.redis_pool_max_size,
            "serializer": PickleSerializer(),
            "noself": True,
            "ttl": self.tools_cache_redis_ttl,
        }
