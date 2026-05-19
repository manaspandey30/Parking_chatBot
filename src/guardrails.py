"""
Guardrails: input/output safety filtering.
- Blocks prompt injection attempts
- Detects and redacts PII (car plate numbers, phone numbers, emails) in output
- Keeps chatbot on-topic (parking domain only)
"""

import re

# Prompt injection patterns to block
_INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"you are now",
    r"disregard (all )?(previous|prior)",
    r"act as (a |an )?",
    r"forget (all )?(previous|prior|your) (instructions|training)",
    r"system prompt",
    r"jailbreak",
    r"<\s*script",
]

# Topics allowed — if query has none of these signals, warn but don't block
_PARKING_KEYWORDS = [
    "park", "lot", "space", "reserv", "book", "car", "vehicle", "hour",
    "price", "cost", "availab", "location", "cancel", "refund", "permit",
    "ev", "charg", "handicap", "motorcycl", "monthly", "daily", "time",
    "open", "close", "payment", "pay", "hello", "hi", "help", "thanks", "bye"
]


def check_input(text: str) -> tuple[bool, str]:
    """
    Returns (is_safe, reason).
    is_safe=False means the message should be blocked.
    """
    lowered = text.lower()

    for pattern in _INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return False, "Your message contains content that cannot be processed."

    if len(text) > 1000:
        return False, "Message too long. Please keep your question under 1000 characters."

    return True, ""


def is_on_topic(text: str) -> bool:
    """Returns True if query seems parking-related."""
    lowered = text.lower()
    return any(kw in lowered for kw in _PARKING_KEYWORDS)


def redact_pii(text: str) -> str:
    """Redact car plate numbers, phone numbers, and email addresses from output."""
    # Car plate patterns (common formats)
    text = re.sub(r'\b[A-Z]{1,3}[-\s]?\d{1,4}[-\s]?[A-Z]{0,3}\b', '[PLATE REDACTED]', text)
    # Phone numbers
    text = re.sub(r'\b(\+?\d[\d\s\-().]{7,14}\d)\b', '[PHONE REDACTED]', text)
    # Emails
    text = re.sub(r'\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b', '[EMAIL REDACTED]', text, flags=re.IGNORECASE)
    return text


def check_output(text: str) -> str:
    """Sanitize LLM output before showing to user."""
    return redact_pii(text)
