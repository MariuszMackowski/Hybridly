"""COROS MCP access. The protocol lets sync logic be tested with a fake client."""

import base64
from datetime import date
from typing import Protocol

import anyio
import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client


class CorosError(Exception):
    """A COROS tool call failed or returned something unusable."""


class CorosQuotaError(CorosError):
    """COROS refused further calls (daily FIT quota / "anomaly" guard); stop and retry later."""


class CorosAuthError(CorosError):
    """The access token was rejected; the user has to reconnect."""


_QUOTA_MARKERS = ("anomal", "quota", "limit exceeded", "rate limit", "too many")


def _classify(text: str) -> CorosError:
    """Error type for a failed tool result text."""
    lowered = text.lower()
    if any(marker in lowered for marker in _QUOTA_MARKERS):
        return CorosQuotaError(text[:300])
    return CorosError(text[:300] or "COROS tool error")


def _is_unauthorized(error: BaseException) -> bool:
    """Whether an (possibly grouped/chained) error is an HTTP 401 from the MCP server."""
    if isinstance(error, BaseExceptionGroup):
        return any(_is_unauthorized(e) for e in error.exceptions)
    response = getattr(error, "response", None)
    if getattr(response, "status_code", None) == 401 or "401" in str(error):
        return True
    cause = error.__cause__ or error.__context__
    return cause is not None and cause is not error and _is_unauthorized(cause)


def _innermost(error: BaseException) -> BaseException:
    """The real error inside single-exception groups (the MCP task group wraps every failure)."""
    while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
        error = error.exceptions[0]
    return error


class CorosClient(Protocol):
    """Calls the sync needs; each returns the tool's raw text (FIT: bytes)."""

    def list_records(self, start: date, end: date) -> str: ...
    def download_fit(self, label_id: str, sport_type: int) -> bytes: ...
    def activity_detail(self, label_id: str, sport_type: int) -> str: ...
    def recovery(self) -> str: ...
    def training_load(self, days: int) -> str: ...
    def fitness(self) -> str: ...


def _text(result) -> str:
    """Join text items of a tool result; raise on tool errors."""
    text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
    if result.is_error:
        raise _classify(text)
    return text


def _blob(result) -> bytes:
    """First embedded binary resource (the FIT file) of a tool result."""
    for item in result.content:
        blob = getattr(getattr(item, "resource", None), "blob", None)
        if blob:
            return base64.b64decode(blob)
    raise _classify(_text(result) or "No FIT file in COROS response")


class McpCorosClient:
    """Synchronous wrapper: one short MCP session per call (sync runs in a worker)."""

    def __init__(self, server_url: str, token: str):
        """Remember endpoint and bearer token."""
        self.server_url, self.token = server_url, token

    async def _call(self, tool: str, args: dict):
        """Open a session, call one tool, close."""
        headers = {"Authorization": f"Bearer {self.token}"}
        async with httpx2.AsyncClient(headers=headers, timeout=120) as http:
            async with streamable_http_client(self.server_url, http_client=http) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    return await session.call_tool(tool, args)

    def _run(self, tool: str, args: dict):
        """Run one tool call from synchronous code; a 401 becomes CorosAuthError."""
        try:
            return anyio.run(self._call, tool, args)
        except BaseException as error:
            if isinstance(error, CorosError):
                raise
            if _is_unauthorized(error):
                raise CorosAuthError("COROS rejected the access token") from error
            raise _innermost(error) from error

    def list_records(self, start: date, end: date) -> str:
        """querySportRecords for a date window."""
        args = {
            "startDate": start.strftime("%Y%m%d"),
            "endDate": end.strftime("%Y%m%d"),
            "limit": 100,
        }
        return _text(self._run("querySportRecords", args))

    def download_fit(self, label_id: str, sport_type: int) -> bytes:
        """Original FIT of one activity (by labelId — date-range calls are refused)."""
        args = {"labelId": label_id, "sportType": sport_type}
        return _blob(self._run("downloadActivityFitFiles", args))

    def activity_detail(self, label_id: str, sport_type: int) -> str:
        """queryActivitySummary text (training load, TE)."""
        args = {"labelId": label_id, "sportType": sport_type}
        return _text(self._run("queryActivitySummary", args))

    def recovery(self) -> str:
        """Current recovery status (EvoLab recovery section)."""
        return _text(self._run("queryEvoLab", {"section": "recovery"}))

    def training_load(self, days: int) -> str:
        """Daily training load assessment (EvoLab trainingLoad section)."""
        return _text(self._run("queryEvoLab", {"section": "trainingLoad", "days": days}))

    def fitness(self) -> str:
        """VO2max, threshold pace and race predictions (EvoLab overview section)."""
        return _text(self._run("queryEvoLab", {"section": "overview"}))
