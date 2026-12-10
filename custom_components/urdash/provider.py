"""Bounded OpenAI Responses transport. Only validated proposals leave this adapter."""

import json
import re
from urllib.parse import urlsplit, urlunsplit

from aiohttp import ClientError

from .contract import CONTRACT, Problem

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4.1-mini"
MAX_PAYLOAD = CONTRACT["maxBytes"] * 2
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.IGNORECASE)
IPV6_AUTHORITY = re.compile(r"\[[^\]]+\](?::[0-9]+)?")


def responses_url(base_url: str) -> str:
    """Resolve an HTTP(S) API base into the provider's Responses endpoint."""
    value = base_url.strip() or DEFAULT_BASE_URL
    invalid = ValueError("Enter an HTTP or HTTPS API base URL.")
    if (
        len(value) > 2048
        or any(
            char.isspace() or ord(char) < 32 or 127 <= ord(char) <= 159
            for char in value
        )
        or any(char in value for char in ("?", "#", "\\"))
        or re.search(r"%(?![0-9a-fA-F]{2})", value)
    ):
        raise invalid
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
        domain = host.encode("idna").decode("ascii") if host and ":" not in host else ""
    except (ValueError, UnicodeError):
        raise invalid from None
    if (
        parts.scheme not in ("http", "https")
        or not host
        or parts.username is not None
        or parts.netloc.endswith(":")
        or port == 0
    ):
        raise invalid
    if ":" in host:
        if not IPV6_AUTHORITY.fullmatch(parts.netloc):
            raise invalid
    elif parts.netloc.startswith("[") or not all(
        HOST_LABEL.fullmatch(label) for label in domain.removesuffix(".").split(".")
    ):
        raise invalid
    path = parts.path.rstrip("/") or "/v1"
    if path.rsplit("/", 1)[-1] == "responses":
        raise invalid
    return urlunsplit((parts.scheme, parts.netloc, path + "/responses", "", ""))


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class OpenAIProvider:
    def __init__(self, session, api_key, model, base_url=""):
        self.session = session
        self.api_key = api_key
        self.model = model
        self.endpoint = responses_url(base_url)
        self.provenance = f"openai:{model}"

    async def propose(self, name, instructions, context, schema):
        payload = encode(
            {
                "model": self.model,
                "store": False,
                "max_output_tokens": 8192,
                "instructions": instructions,
                "input": encode(context),
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": name,
                        "strict": True,
                        "schema": schema,
                    }
                },
            }
        )
        if len(payload.encode()) > MAX_PAYLOAD:
            raise Problem(
                "invalid_input", "Generation context is too large. Narrow its scope."
            )
        try:
            async with self.session.post(
                self.endpoint,
                data=payload.encode(),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    raise Problem(
                        "provider_unavailable",
                        "OpenAI could not complete the request. Check the endpoint, model, key and quota.",
                    )
                raw = bytearray()
                async for chunk in response.content.iter_chunked(16384):
                    raw.extend(chunk)
                    if len(raw) > MAX_PAYLOAD:
                        raise Problem(
                            "invalid_document",
                            "Provider response exceeds the size budget.",
                        )
        except ClientError:
            raise Problem(
                "provider_unavailable", "Could not reach OpenAI. Retry generation."
            ) from None
        try:
            body = json.loads(raw)
            if body["status"] != "completed":
                raise Problem(
                    "provider_unavailable",
                    "OpenAI returned an incomplete response. Retry with a narrower request.",
                )
            [text] = [
                part["text"]
                for message in body["output"]
                if message["type"] == "message"
                for part in message["content"]
                if part["type"] == "output_text"
            ]
            result = json.loads(text)
        except (KeyError, ValueError, TypeError, RecursionError):
            raise Problem(
                "invalid_document", "OpenAI returned no usable structured proposal."
            ) from None
        return result
