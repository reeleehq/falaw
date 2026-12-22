"""Typed exceptions for falaw operations.

The bare ``fal_client`` exposes ``FalClientError``, ``FalClientHTTPError``, and
``FalClientTimeoutError``. These are correct but coarse — every 403, 429,
402, and timeout looks the same to a caller. This module wraps fal_client
errors in a more specific hierarchy so:

- An agent can catch :class:`FalAccountLocked` and surface a "go fix billing"
  message instead of debugging a generic 403.
- A retry layer can catch :class:`FalRateLimited` and back off, but let
  :class:`FalAccountLocked` propagate (no amount of retry will fix it).
- Scripts can catch :class:`FalDurationOutOfRange` to fall back to splitting
  a shot, instead of silently truncating to whatever the model produced.

Use :func:`translate` to convert a fal_client exception to the appropriate
typed subclass — :func:`falaw.core.call_fal` does this automatically.

Examples
--------

>>> err = FalAccountLocked(
...     "account locked",
...     status_code=403,
...     detail="Verify your email at fal.ai/settings",
...     url="https://fal.ai/dashboard/billing",
... )
>>> err.url
'https://fal.ai/dashboard/billing'
>>> isinstance(err, FalError)
True
"""

from __future__ import annotations

import errno
import os
import re
import socket
import ssl
import urllib.error
from http import HTTPStatus
from typing import Any
from urllib.parse import unquote, urlsplit

# --- What a message may say about a URL --------------------------------------
#
# A signed or shared link is itself the permission to read what it points at, in its
# path or in its query, and messages end up in logs, job records and replies. So a
# message names a host at most; the URL itself is an attribute of the error.


def url_host(url: str) -> str:
    """The host of ``url``, or what kind of thing it is when it has none.

    >>> url_host("https://cdn.example/k/SECRET/a.png?token=SECRET")
    'cdn.example'
    >>> url_host("file:///home/x/a.png"), url_host("not a url")
    ('a local file', 'an unreadable link')
    """
    try:
        parts = urlsplit(str(url))
        host = parts.hostname
    except ValueError:
        return "an unreadable link"
    if host:  # what is no host name may be the rest of the link
        return host if _HOST.fullmatch(host) else "an unreadable link"
    return "a local file" if parts.scheme == "file" else "an unreadable link"


_HOST = re.compile(r"[\w.:-]+")
# Up to a space, a double quote, a closing tag or a line break written "\n": a link may
# hold any other character, and JSON may write its "/" as "\/" and its "&" as "\u0026".
# Every pattern here takes a time that grows with the text, not with its square (a caller's
# own long prompt can come back in an error): hence the bounded scheme.
_LINK = re.compile(
    r"""[a-z][a-z0-9+.-]{0,20}(?::(?:\\*/){2}|%3A(?:%2F){2})(?:(?!</|\\[nr])[^\s"])+""",
    re.IGNORECASE,
)
_AFTER_A_LINK = "\\'`<>()[]{},.;:!?*"
_ESCAPED_SLASH = re.compile(r"(?<!\\)\\+/")
# A key holds a digit or a ":", and no "/" as a model's name does.
_KEY_IN_A_HEADER = re.compile(
    r"""\b(Key|Bearer)\s+(?=[^\s'"\\]*[\d:])[^\s'"\\/]{16,}(?![^\s'"\\])""",
    re.IGNORECASE,
)


def hide_links(text: str) -> str:
    """``text`` with each URL in it replaced by its host, and a key sent in a header left out.

    What is seen is a link with its scheme, written plainly, as JSON escapes it or
    percent-encoded once. Not ``cdn.example/a.png?token=...``, nor what follows a space.

    >>> hide_links('{"loc": "image_url", "input": "https://cdn.example/a.png?token=SECRET"}')
    '{"loc": "image_url", "input": "(a link to cdn.example)"}'
    """

    def host_only(found: re.Match) -> str:
        link = found[0]
        after = link[len(link.rstrip(_AFTER_A_LINK)) :]
        encoded = ":" not in link.split("/", 1)[0]
        plain = unquote(link) if encoded else _ESCAPED_SLASH.sub("/", link)
        return f"(a link to {url_host(plain)})" + after

    text = _KEY_IN_A_HEADER.sub(lambda m: f"{m[1]} (hidden)", text)
    return _LINK.sub(host_only, text)


def failure_kind(exc: BaseException) -> str:
    """What went wrong, without ``exc``'s own text, which may repeat a URL whole.

    >>> failure_kind(TimeoutError("GET https://cdn.example/a.png?token=SECRET timed out"))
    'TimeoutError'
    >>> failure_kind(OSError(errno.ENOSPC, "/srv/SECRET"))
    'OSError (No space left on device)'
    """
    if isinstance(exc, FalError):  # its text is ours
        return hide_links(f"{type(exc).__name__}: {exc}")
    reason = getattr(exc, "reason", None)
    if type(exc) is urllib.error.URLError and isinstance(reason, BaseException):
        return failure_kind(reason) if reason is not exc else type(exc).__name__
    status = getattr(exc, "code", None)
    if not isinstance(exc, urllib.error.HTTPError):
        status = getattr(getattr(exc, "response", None), "status_code", None)
    if isinstance(status, int):
        known = status in HTTPStatus._value2member_map_
        return f"HTTP {status}" + (f" {HTTPStatus(status).phrase}" if known else "")
    code = getattr(exc, "errno", None)
    # These two number their errors their own way.
    known = isinstance(exc, OSError) and not isinstance(
        exc, (ssl.SSLError, socket.gaierror)
    )
    known = known and isinstance(code, int) and code in errno.errorcode
    return type(exc).__name__ + (f" ({os.strerror(code)})" if known else "")


class FalError(Exception):
    """Base for all falaw-raised exceptions."""


class FalClientNotInstalled(FalError, ImportError):
    """A real network call was attempted but the fal.ai client is not installed.

    ``pip install falaw`` carries no fal.ai client, so that callers that only
    build, price, hash and cache plans install none. Anything that actually
    reaches fal.ai needs the ``fal`` extra: ``pip install 'falaw[fal]'``.
    It is an :class:`ImportError`, so ``except ImportError`` still matches.
    """

    INSTALL_HINT = "pip install 'falaw[fal]'"

    def __init__(self, what: str = "calling fal.ai", *, missing: str = "fal_client"):
        super().__init__(
            f"{what} needs the {missing!r} package, which falaw no longer installs "
            f"by default. Install the extra: {self.INSTALL_HINT}"
        )
        self.name = missing


def import_fal_client():
    """Import and return ``fal_client``, or raise :class:`FalClientNotInstalled`."""
    try:
        import fal_client  # type: ignore[import-untyped]
    except ImportError as e:
        raise FalClientNotInstalled("calling a fal.ai model") from e
    return fal_client


def import_httpx(what: str = "fetching from fal.ai"):
    """Import and return ``httpx`` (part of the ``fal`` extra), or raise
    :class:`FalClientNotInstalled`."""
    try:
        import httpx  # type: ignore[import-untyped]
    except ImportError as e:
        raise FalClientNotInstalled(what, missing="httpx") from e
    return httpx


class FalHTTPError(FalError):
    """Wraps an HTTP error from fal.ai with the original status, body, and headers.

    Subclasses pick out specific status codes / patterns. Use this base when
    you want to catch any HTTP failure (e.g. for retry).
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        detail: str = "",
        body: Any = None,
        headers: dict[str, str] | None = None,
        application: str | None = None,
        url: str | None = None,
        cause: BaseException | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail
        self.body = body
        self.headers = headers or {}
        self.application = application
        self.url = url
        self.__cause__ = cause


class FalAccountLocked(FalHTTPError):
    """fal account is locked / suspended / awaiting verification.

    Typical 403 with a body indicating the account is not in good standing.
    No amount of retrying or model-switching will fix this — the user has
    to act (verify email, top up billing, contact support).
    """


class FalUnauthorized(FalHTTPError):
    """Missing or invalid API credentials — typical 401."""


class FalRateLimited(FalHTTPError):
    """fal is throttling requests — typical 429.

    ``retry_after_s`` is parsed from the ``Retry-After`` header if present,
    else ``None`` (caller decides backoff).
    """

    def __init__(
        self,
        message: str,
        *,
        retry_after_s: float | None = None,
        **kwargs,
    ):
        super().__init__(message, **kwargs)
        self.retry_after_s = retry_after_s


class FalInsufficientFunds(FalHTTPError):
    """Account balance is insufficient — typical 402."""


class FalBadRequest(FalHTTPError):
    """Server rejected the request payload — typical 400 / 422."""


class FalServerError(FalHTTPError):
    """fal-side server error — typical 5xx. Generally retryable."""


class FalTimeout(FalError):
    """The fal call timed out before producing a result."""

    def __init__(
        self, message: str, *, elapsed_s: float, application: str | None = None
    ):
        super().__init__(message)
        self.elapsed_s = elapsed_s
        self.application = application


class FalModelHung(FalError):
    """A model was queued but never returned — distinct from a network timeout.

    Raised by higher-level orchestration that sets a per-call wall-clock
    budget (e.g. "give up on this lipsync after 5 minutes and pick another model").
    """

    def __init__(self, message: str, *, model_id: str, elapsed_s: float):
        super().__init__(message)
        self.model_id = model_id
        self.elapsed_s = elapsed_s


class FalDurationOutOfRange(FalError):
    """The requested duration is outside what the model can produce.

    Raised by Plan/Execute when the caller asks for ``duration_s`` that the
    model's declared ``expected_duration_range`` cannot satisfy. Callers can
    catch this to split the shot, repeat it, or pick a different model.
    """

    def __init__(
        self,
        message: str,
        *,
        model_id: str,
        requested: float,
        valid_range: tuple[float, float],
    ):
        super().__init__(message)
        self.model_id = model_id
        self.requested = requested
        self.valid_range = valid_range


class FalTermsViolation(FalError):
    """The model's terms of service forbid (or leave unknown) this use.

    Raised by :func:`falaw.terms.check_terms` at plan time (``plan_*``) and, opt-in, at
    execution time (``execute(..., terms_context=)``) — before any call,
    not audited after. ``unknown`` refuses, like ``has_unknown_costs`` does
    for money. The message names the model, the backend, the clause and the
    ledger row's ``source_url``; the same fields are attributes.
    """

    def __init__(
        self,
        message: str,
        *,
        model_id: str,
        backend: str,
        clause: str,
        source_url: str = "",
    ):
        super().__init__(message)
        self.model_id = model_id
        self.backend = backend
        self.clause = clause
        self.source_url = source_url


class FalAssetFetchError(FalError):
    """The bytes behind a fal-served asset URL could not be retrieved.

    Raised by :mod:`falaw.content` when content-addressing an artifact fails —
    the URL 404s (fal deletes expired files permanently), the transfer errors,
    or the response is empty. It is deliberately **loud**: returning an
    Artifact whose ``asset_id`` is not the SHA-256 of any bytes would break
    ``lacing.Artifact``'s content-hash contract and poison every downstream
    cache key derived from it.

    The message names the host at most. ``url`` is the whole URL, and ``cause`` the
    transport's own error, whose text may repeat it: neither is safe to log or show, nor
    is a traceback, which prints the ``cause``.
    """

    def __init__(self, message: str, *, url: str, cause: BaseException | None = None):
        super().__init__(message)
        self.url = url
        self.cause = cause


class FalNonCanonicalArgument(FalError):
    """An argument cannot be canonicalised into falaw's hashed JSON form.

    Raised by :mod:`falaw.canonical` when a value reaches a key-composition
    site (the per-call cache key, ``plan_hash``, the dry-run artifact id) that
    JSON cannot represent faithfully: a non-JSON object, a non-finite float,
    or a non-string mapping key. Deliberately **loud**: the old behaviour —
    ``json.dumps(..., default=str)`` — silently collided structurally
    different calls into one cache key, handing back the *wrong artifact* as
    a supposed saving (falaw#17).

    ``path`` names the offending node, e.g. ``arguments.extra.ref``.
    """

    def __init__(self, message: str, *, path: str):
        super().__init__(message)
        self.path = path


class FalPromptTooLong(FalError, ValueError):
    """The prompt exceeds the model's hard length cap (falaw#76).

    Raised before any call is queued: fal answers an over-long prompt with an
    HTTP 422 only after the request round-trips. ``limit``/``length`` are in
    characters.
    """

    def __init__(self, message: str, *, model: str, limit: int, length: int):
        super().__init__(message)
        self.model = model
        self.limit = limit
        self.length = length


# --- Translation from fal_client errors --------------------------------------


_LOCK_PATTERNS = (
    "account is locked",
    "account locked",
    "account is suspended",
    "verify your email",
    "verify your account",
)


def translate(exc: BaseException, *, application: str | None = None) -> BaseException:
    """Convert an underlying fal_client / network exception to a typed falaw exception.

    Returns the original exception unchanged if no specific subclass applies
    (so callers always get *something* — never silently swallowed).

    Logic:

    - ``FalClientHTTPError`` with 403 + lock-pattern body → :class:`FalAccountLocked`
    - ``FalClientHTTPError`` with 401 → :class:`FalUnauthorized`
    - ``FalClientHTTPError`` with 402 → :class:`FalInsufficientFunds`
    - ``FalClientHTTPError`` with 429 → :class:`FalRateLimited` (parses Retry-After)
    - ``FalClientHTTPError`` with 4xx → :class:`FalBadRequest`
    - ``FalClientHTTPError`` with 5xx → :class:`FalServerError`
    - ``FalClientTimeoutError`` → :class:`FalTimeout`
    - anything else → returned unchanged, with whatever its own text says: a
      transport's may repeat a URL (:func:`hide_links` before showing it)
    """
    try:
        import fal_client  # type: ignore[import-untyped]
    except ImportError:
        return exc

    # Tests stub `fal_client` with a SimpleNamespace that may lack these
    # classes; use getattr to fall back to the bare exception type.
    timeout_cls = getattr(fal_client, "FalClientTimeoutError", None)
    http_cls = getattr(fal_client, "FalClientHTTPError", None)

    if timeout_cls is not None and isinstance(exc, timeout_cls):
        elapsed = getattr(exc, "elapsed_s", None) or 0.0
        return FalTimeout(
            f"call_fal({application!r}) timed out after {elapsed}s",
            elapsed_s=float(elapsed),
            application=application,
        )

    if http_cls is None or not isinstance(exc, http_cls):
        return exc

    status = exc.status_code
    headers = dict(exc.response_headers) if exc.response_headers else {}
    body_text, body_obj = _read_body(exc)
    body_lower = body_text.lower() if body_text else ""
    # fal repeats the inputs it refuses, links included; `detail` keeps its whole answer
    said = hide_links(str(body_text or exc.message))

    common = dict(
        status_code=status,
        detail=body_text,
        body=body_obj,
        headers=headers,
        application=application,
        cause=exc,
    )

    if status == 403 and any(p in body_lower for p in _LOCK_PATTERNS):
        return FalAccountLocked(
            f"fal account locked / unverified (HTTP 403): {said}",
            url="https://fal.ai/dashboard/billing",
            **common,
        )
    if status == 401:
        return FalUnauthorized(
            f"unauthorized (HTTP 401) — check FAL_KEY: {said}",
            **common,
        )
    if status == 402:
        return FalInsufficientFunds(
            f"insufficient funds (HTTP 402): {said}",
            url="https://fal.ai/dashboard/billing",
            **common,
        )
    if status == 429:
        retry_after = _parse_retry_after(headers.get("retry-after"))
        return FalRateLimited(
            f"rate limited (HTTP 429): {said}",
            retry_after_s=retry_after,
            **common,
        )
    if 400 <= status < 500:
        return FalBadRequest(
            f"bad request (HTTP {status}): {said}",
            **common,
        )
    if 500 <= status < 600:
        return FalServerError(
            f"fal server error (HTTP {status}): {said}",
            **common,
        )

    # Unknown status — wrap conservatively but still surface specifics.
    return FalHTTPError(
        f"HTTP {status}: {said}",
        **common,
    )


def _read_body(exc) -> tuple[str, Any]:
    """Best-effort read of an httpx-backed FalClientHTTPError's body.

    fal_client swallows the JSON body in __str__; we go to .response directly.
    Returns (text, parsed-object-or-None). Both are best-effort.
    """
    response = getattr(exc, "response", None)
    if response is None:
        return ("", None)
    text = ""
    try:
        text = response.text or ""
    except Exception:
        pass
    parsed = None
    try:
        parsed = response.json()
        # Prefer the "detail" / "message" / "error" sub-field if present.
        if isinstance(parsed, dict):
            for key in ("detail", "message", "error"):
                if key in parsed and isinstance(parsed[key], str):
                    text = parsed[key]
                    break
    except Exception:
        pass
    return (text, parsed)


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        # Could be an HTTP-date; we don't bother parsing — None is fine.
        return None
