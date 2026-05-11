"""
sender.py — delivers the formatted digest to Telegram.

Uses python-telegram-bot in its simple synchronous (non-webhook) mode.
Sends each chunk as a separate message, with a short pause between them
to avoid hitting Telegram's flood control limits.
"""

import asyncio
import logging
import time

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config import settings

logger = logging.getLogger(__name__)

# Pause between messages when sending multi-chunk digests
_INTER_MESSAGE_DELAY = 1.0


async def _send_messages(chunks: list[str]) -> None:
    """Async core — sends each chunk to the configured Telegram chat."""
    bot = Bot(token=settings.telegram_bot_token)

    async with bot:
        for i, chunk in enumerate(chunks, 1):
            try:
                await bot.send_message(
                    chat_id=settings.telegram_chat_id,
                    text=chunk,
                    parse_mode=ParseMode.MARKDOWN_V2,
                    disable_web_page_preview=True,
                )
                logger.info("Sent chunk %d/%d (%d chars).", i, len(chunks), len(chunk))
            except TelegramError as exc:
                # If MarkdownV2 parsing fails, retry as plain text so the
                # digest still reaches you rather than silently failing.
                logger.warning(
                    "MarkdownV2 send failed (%s) — retrying as plain text.", exc
                )
                try:
                    await bot.send_message(
                        chat_id=settings.telegram_chat_id,
                        text=chunk,
                        disable_web_page_preview=True,
                    )
                    logger.info("Sent chunk %d/%d as plain text fallback.", i, len(chunks))
                except TelegramError as exc2:
                    logger.error("Plain text fallback also failed: %s", exc2)
                    raise

            if i < len(chunks):
                time.sleep(_INTER_MESSAGE_DELAY)


def send_digest(chunks: list[str]) -> None:
    """
    Synchronous entry point — runs the async sender and blocks until done.
    Call this from main.py.
    """
    if not chunks:
        logger.warning("send_digest() called with no chunks — nothing to send.")
        return

    logger.info("Sending digest (%d chunk(s)) to Telegram …", len(chunks))
    asyncio.run(_send_messages(chunks))
    logger.info("Digest delivered successfully.")