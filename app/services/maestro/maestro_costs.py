"""
Which AI model each kind of work uses, and what it costs.

Agents whose mistakes are expensive (pay, HR, tax) use the "expert" models. The
rest use the "everyday" ones. Each agent's file says which. When a model changes,
add its price here: the monthly allowances are worked out from these.
"""
import logging
import os
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

MODELS = {
    "anthropic": {
        "expert": ("MAESTRO_EXPERT_MODEL", "claude-opus-5-6"),
        "everyday": ("MAESTRO_EVERYDAY_MODEL", "claude-sonnet-5-6"),
    },
    "openai": {
        "expert": ("MAESTRO_OPENAI_EXPERT_MODEL", "gpt-6-sol"),
        "everyday": ("MAESTRO_OPENAI_EVERYDAY_MODEL", "gpt-6-luna"),
    },
}

# US dollars per million tokens: new input, input read from the cache, output.
# Published prices, checked December 2026.
PRICES = {
    "claude-opus-5-6": (4, 0.20, 20),
    "claude-opus-5-5": (4, 0.20, 20),
    "claude-sonnet-5-6": (2, 0.10, 10),
    "claude-sonnet-5-5": (2, 0.10, 10),
    "claude-sonnet-5": (2, 0.20, 10),
    "gpt-6-sol": (2, 0.20, 10),
    "gpt-6-luna": (0.10, 0.01, 0.50),
}
UNKNOWN_PRICE = (5, 0.50, 25)  # above every price here, so budgets aren't overspent
CACHE_WRITE = 1.25  # times the new input price
WEB_SEARCH = 0.01  # each
CHARS_PER_TOKEN = 3  # on the high side, for answers that stop before usage is reported


def model_for(provider: str, level: str) -> str:
    variable, default = MODELS[provider][level]
    return os.getenv(variable) or default


class Meter:
    """Adds up the cost of one question, which can take several requests."""

    def __init__(self):
        self.cost = 0.0

    def _add(self, model: str, new: int, written: int, cached: int, output: int) -> None:
        price = PRICES.get(model)
        if not price:
            logger.warning("Maestro: no price for %s, so it is charged at the highest rate", model)
            price = UNKNOWN_PRICE
        new_price, cached_price, output_price = price
        self.cost += ((new + written * CACHE_WRITE) * new_price + cached * cached_price
                      + output * output_price) / 1_000_000

    def add_claude(self, reply: Any) -> None:
        usage = reply.usage.to_dict()
        attempts: List[Dict[str, Any]] = usage.get("iterations") or []
        # After a safety fallback, the totals leave out the attempts that were declined
        if not any(a.get("type") == "fallback_message" for a in attempts):
            attempts = [usage]
        for attempt in attempts:
            output = attempt.get("output_tokens") or 0
            if reply.stop_reason is None:  # interrupted, so the final count never came
                text = sum(len(getattr(block, "text", None) or "") for block in reply.content)
                output = max(output, text // CHARS_PER_TOKEN)
            self._add(attempt.get("model") or reply.model, attempt.get("input_tokens") or 0,
                      attempt.get("cache_creation_input_tokens") or 0,
                      attempt.get("cache_read_input_tokens") or 0, output)
        self.cost += ((usage.get("server_tool_use") or {}).get("web_search_requests") or 0) * WEB_SEARCH

    def add_openai(self, model: str, usage: Any, sent_chars: int, answer_chars: int) -> None:
        if usage is None:
            self._add(model, sent_chars // CHARS_PER_TOKEN, 0, 0, answer_chars // CHARS_PER_TOKEN)
            return
        usage = usage.to_dict()
        details = usage.get("prompt_tokens_details") or {}
        cached, written = details.get("cached_tokens") or 0, details.get("cache_write_tokens") or 0
        self._add(model, max(usage["prompt_tokens"] - cached - written, 0), written, cached,
                  usage["completion_tokens"])
