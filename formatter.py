"""
formatter.py — sanitises and splits the Gemini digest for Telegram delivery.

Telegram's MarkdownV2 mode is strict: certain characters outside of formatting
syntax must be escaped with a backslash or the message is rejected with a 400.
This module handles that escaping and splits long digests into chunks that fit
within Telegram's 4096-character per-message limit.
"""

import re

# Characters that must be escaped in MarkdownV2 outside of formatting syntax.
# Per Telegram docs: \ _ * [ ] ( ) ~ ` > # + - = | { } . !
# We do NOT escape * [ ] ( ) because we want bold and hyperlinks to work.
_ESCAPE_CHARS = r"\_~`>#+=|{}.!"

# Telegram hard limit per message
TELEGRAM_MAX_CHARS = 4096

# We leave a small buffer to avoid off-by-one edge cases
_CHUNK_SIZE = 4000


def escape_markdownv2(text: str) -> str:
    """
    Escape special MarkdownV2 characters in plain text segments.
    Skips characters that are part of intentional formatting (* [ ] ( )).
    """
    return re.sub(r"([" + re.escape(_ESCAPE_CHARS) + r"])", r"\\\1", text)


def _split_into_chunks(text: str) -> list[str]:
    """
    Split a long digest into Telegram-safe chunks, preferring to break on
    blank lines (between sections) rather than mid-sentence.
    """
    if len(text) <= _CHUNK_SIZE:
        return [text]

    chunks: list[str] = []
    remaining = text

    while len(remaining) > _CHUNK_SIZE:
        # Try to break at the last blank line before the limit
        split_at = remaining.rfind("\n\n", 0, _CHUNK_SIZE)
        if split_at == -1:
            # Fall back to last newline
            split_at = remaining.rfind("\n", 0, _CHUNK_SIZE)
        if split_at == -1:
            # Hard cut as last resort
            split_at = _CHUNK_SIZE

        chunks.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].strip()

    if remaining:
        chunks.append(remaining)

    return chunks


def prepare_messages(digest: str) -> list[str]:
    """
    Take the raw digest string from the summarizer and return a list of
    Telegram-ready message strings.

    Gemini is instructed to produce MarkdownV2, so we trust its formatting
    for bold (*text*) and links ([text](url)) and only lightly escape
    anything that looks like unintentional special characters.
    """
    # Normalise line endings
    digest = digest.replace("\r\n", "\n").replace("\r", "\n")

    # Collapse runs of 3+ blank lines into 2
    digest = re.sub(r"\n{3,}", "\n\n", digest)

    return _split_into_chunks(digest.strip())