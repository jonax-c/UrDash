"""Short-lived, single-use confirmations for higher-risk device commands."""

from secrets import token_hex
from time import monotonic

from .contract import Problem

TTL_SECONDS = 30
MAX_PENDING = 64


class Confirmations:
    def __init__(self):
        self.tokens = {}

    def prepare(self, subject):
        now = monotonic()
        self.tokens = {
            key: pending
            for key, pending in self.tokens.items()
            if pending[1] > now and pending[0] != subject
        }
        if len(self.tokens) >= MAX_PENDING:
            raise Problem(
                "confirmation_limit", "Wait for existing confirmations to expire."
            )
        token = token_hex(24)
        self.tokens[token] = (subject, now + TTL_SECONDS)
        return token

    def consume(self, token, subject):
        pending = self.tokens.get(token)
        if pending is None or pending[0] != subject or pending[1] <= monotonic():
            raise Problem("confirmation_required", "Confirm this device action again.")
        del self.tokens[token]
