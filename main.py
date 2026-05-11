"""
main.py — daily AI digest pipeline orchestrator.

Run manually:        python main.py
Schedule with cron:  0 8 * * * cd /path/to/ai-digest && venv/Scripts/python main.py
"""

import logging
import os
import sys
from datetime import datetime, UTC

from collector import fetch_posts
from filter import filter_posts
from formatter import prepare_messages
from sender import send_digest
from summarizer import summarize
from config import settings

# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run() -> None:
    logger.info("=== AI Digest pipeline starting ===")
    date_str = datetime.now(UTC).strftime("%B %d, %Y")

    # ── 1. Collect ─────────────────────────────────────────────────────────────
    posts = fetch_posts()
    if not posts:
        logger.error("No posts collected — aborting.")
        sys.exit(1)

    # ── 2. Filter ──────────────────────────────────────────────────────────────
    filtered = filter_posts(posts)
    if not filtered:
        logger.warning("No new posts after filtering — skipping today's digest.")
        sys.exit(0)

    # ── 3. Summarize ───────────────────────────────────────────────────────────
    digest = summarize(filtered, date_str)

    # ── 4. Save digest to disk (optional debug aid) ────────────────────────────
    try:
        os.makedirs(os.path.dirname(settings.last_digest_path) or ".", exist_ok=True)
        with open(settings.last_digest_path, "w", encoding="utf-8") as f:
            f.write(digest)
        logger.info("Digest saved to %s", settings.last_digest_path)
    except OSError as exc:
        logger.warning("Could not save digest to disk: %s", exc)

    # ── 5. Format ──────────────────────────────────────────────────────────────
    chunks = prepare_messages(digest)
    logger.info("Digest split into %d chunk(s).", len(chunks))

    # ── 6. Send ────────────────────────────────────────────────────────────────
    send_digest(chunks)

    logger.info("=== AI Digest pipeline complete ===")


if __name__ == "__main__":
    run()