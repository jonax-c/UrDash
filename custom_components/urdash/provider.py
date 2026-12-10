"""Bounded OpenAI Responses transport. Only validated proposals leave this adapter."""

import json

from aiohttp import ClientError

from .contract import CONTRACT, Problem

OPENAI_RESPONSES = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = "gpt-4.1-mini"
MAX_PAYLOAD = CONTRACT["maxBytes"] * 2


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class OpenAIProvider:
    def __init__(self, session, api_key, model):
        self.session = session
        self.api_key = api_key
        self.model = model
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
                OPENAI_RESPONSES,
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
                        "OpenAI could not complete the request. Check the model, key and quota.",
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
