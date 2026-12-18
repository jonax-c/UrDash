"""Bounded OpenAI Responses transport. Only validated proposals leave this adapter."""

import asyncio
import json
import re
from base64 import b64encode
from urllib.parse import urlsplit, urlunsplit

from aiohttp import ClientError

from .contract import CONTRACT, Problem

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4.1-mini"
MAX_PAYLOAD = CONTRACT["maxBytes"] * 2
TEST_TIMEOUT_SECONDS = 15
TEST_SCHEMA = {
    "type": "object",
    "properties": {"ok": {"type": "boolean", "enum": [True]}},
    "required": ["ok"],
    "additionalProperties": False,
}
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.IGNORECASE)
IPV6_AUTHORITY = re.compile(r"\[[^\]]+\](?::[0-9]+)?")
MISSING_MODEL = re.compile(
    r"\bmodel\b.{0,256}\b(?:not found|does not exist|is not available)\b", re.IGNORECASE
)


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


def connection_error(status, body):
    """Map upstream failures to fixed messages without exposing response text."""
    if status in (401, 403):
        return Problem(
            "authentication_failed",
            "The endpoint rejected the API key or denied access (401/403).",
        )
    if status in (408, 504):
        return Problem("connection_timeout", "The endpoint timed out.")
    if status == 429:
        return Problem(
            "rate_limited", "The endpoint reported a rate or quota limit (429)."
        )
    if status in (400, 404, 422):
        try:
            error = json.loads(body)["error"]
            message = error.get("message", "") if isinstance(error, dict) else error
            missing = isinstance(message, str) and MISSING_MODEL.search(message)
            if (
                missing
                or error.get("code")
                in (
                    "model_not_found",
                    "unknown_model",
                    "invalid_model",
                    "model_does_not_exist",
                )
                or error.get("param") == "model"
            ):
                return Problem(
                    "model_unavailable",
                    "The endpoint does not recognize or allow the selected model.",
                )
        except (AttributeError, KeyError, ValueError, TypeError, RecursionError):
            pass
    if status in (400, 404, 405, 415, 422, 501):
        return Problem(
            "unsupported_endpoint",
            "The endpoint rejected the Responses or Structured Outputs request.",
        )
    return Problem("provider_unavailable", f"The endpoint returned HTTP {status}.")


async def read_error_body(response):
    try:
        return await response.content.readexactly(8192)
    except asyncio.IncompleteReadError as error:
        return error.partial


def structured_result(raw):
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
        return json.loads(text)
    except (KeyError, ValueError, TypeError, RecursionError):
        raise Problem(
            "invalid_document", "OpenAI returned no usable structured proposal."
        ) from None


class OpenAIProvider:
    def __init__(self, session, api_key, model, base_url=""):
        self.session = session
        self.api_key = api_key
        self.model = model
        self.endpoint = responses_url(base_url)
        self.provenance = f"openai:{model}"

    def _payload(self, name, instructions, prompt, schema, max_output_tokens):
        return {
            "model": self.model,
            "store": False,
            "max_output_tokens": max_output_tokens,
            "instructions": instructions,
            "input": prompt,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": name,
                    "strict": True,
                    "schema": schema,
                }
            },
        }

    async def _request(self, payload, *, test=False):
        data = encode(payload).encode()
        if len(data) > MAX_PAYLOAD:
            raise Problem(
                "invalid_input", "Generation context is too large. Narrow its scope."
            )
        try:
            async with self.session.post(
                self.endpoint,
                data=data,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    if test:
                        body = (
                            await read_error_body(response)
                            if response.status in (400, 404, 422)
                            else b""
                        )
                        raise connection_error(response.status, body)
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
        except TimeoutError:
            raise
        except ClientError:
            if test:
                raise Problem(
                    "cannot_connect", "Could not connect to the configured endpoint."
                ) from None
            raise Problem(
                "provider_unavailable", "Could not reach OpenAI. Retry generation."
            ) from None
        return raw

    async def propose(self, name, instructions, context, schema):
        payload = self._payload(name, instructions, encode(context), schema, 8192)
        return structured_result(await self._request(payload))

    async def describe_reference(self, image, instructions, schema):
        prompt = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Describe the visual treatment using the schema.",
                    },
                    {
                        "type": "input_image",
                        "image_url": "data:image/jpeg;base64,"
                        + b64encode(image).decode("ascii"),
                        "detail": "high",
                    },
                ],
            }
        ]
        payload = self._payload(
            "urdash_reference_style", instructions, prompt, schema, 3072
        )
        try:
            return structured_result(await self._request(payload))
        except Problem as error:
            if error.code == "invalid_document":
                raise
            raise Problem(
                "reference_provider_unavailable",
                "The configured provider could not analyze the reference. Check that the model accepts images and structured output.",
            ) from None

    async def test_connection(self):
        payload = self._payload(
            "urdash_connection_test",
            "Return exactly the requested JSON object.",
            '{"ok":true}',
            TEST_SCHEMA,
            128,
        )
        try:
            async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
                raw = await self._request(payload, test=True)
        except TimeoutError:
            raise Problem(
                "connection_timeout",
                f"The connection test timed out after {TEST_TIMEOUT_SECONDS} seconds.",
            ) from None

        try:
            result = structured_result(raw)
        except Problem:
            raise Problem(
                "unsupported_endpoint",
                "The endpoint did not return a completed Structured Outputs response for this model.",
            ) from None
        if (
            not isinstance(result, dict)
            or result.keys() != {"ok"}
            or result["ok"] is not True
        ):
            raise Problem(
                "unsupported_endpoint",
                "The response did not match the requested Structured Outputs schema.",
            )
