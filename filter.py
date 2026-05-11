"""
filter.py — removes low-quality and already-seen posts.

Two filters applied in sequence:
  1. Score filter  — drops posts below settings.min_score
  2. Dedup filter  — drops posts whose ID was seen in a previous run

Seen IDs are persisted to a local JSON file so dedup works across daily runs.
"""

import json
import logging
import os
from datetime import datetime, timedelta

from collector import RedditPost
from config import settings

logger = logging.getLogger(__name__)

# How many days to keep seen IDs before expiring them.
# Prevents the file growing unboundedly over months.
SEEN_ID_TTL_DAYS = 7


# ── Persistence helpers ────────────────────────────────────────────────────────

def _load_seen_ids() -> dict[str, str]:
    """
    Load the seen-IDs store from disk.
    Returns a dict of {post_id: iso_timestamp_when_seen}.
    """
    path = settings.seen_ids_path
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read seen_ids file (%s) — starting fresh.", exc)
        return {}


def _save_seen_ids(seen: dict[str, str]) -> None:
    """Persist the seen-IDs store to disk, creating directories if needed."""
    path = settings.seen_ids_path
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(seen, f, indent=2)


def _expire_old_ids(seen: dict[str, str]) -> dict[str, str]:
    """Drop entries older than SEEN_ID_TTL_DAYS to keep the file lean."""
    cutoff = datetime.utcnow() - timedelta(days=SEEN_ID_TTL_DAYS)
    kept = {
        pid: ts for pid, ts in seen.items()
        if datetime.fromisoformat(ts) > cutoff
    }
    dropped = len(seen) - len(kept)
    if dropped:
        logger.debug("Expired %d old seen IDs.", dropped)
    return kept


# ── Main filter function ───────────────────────────────────────────────────────

def filter_posts(posts: list[RedditPost]) -> list[RedditPost]:
    """
    Apply score and dedup filters to a list of raw posts.
    Saves newly accepted post IDs back to the seen-IDs store.
    Returns the filtered list, sorted by score descending.
    """
    # ── Step 1: score filter ───────────────────────────────────────────────────
    before_score = len(posts)
    posts = [p for p in posts if p.score >= settings.min_score]
    logger.info(
        "Score filter (min=%d): %d → %d posts",
        settings.min_score, before_score, len(posts),
    )

    # ── Step 2: dedup filter ───────────────────────────────────────────────────
    seen = _load_seen_ids()
    seen = _expire_old_ids(seen)

    before_dedup = len(posts)
    new_posts = [p for p in posts if p.id not in seen]
    logger.info(
        "Dedup filter: %d → %d posts (%d already seen)",
        before_dedup, len(new_posts), before_dedup - len(new_posts),
    )

    if not new_posts:
        logger.warning("All posts were filtered out — nothing to summarize today.")
        return []

    # ── Step 3: persist new IDs ────────────────────────────────────────────────
    now = datetime.utcnow().isoformat()
    for p in new_posts:
        seen[p.id] = now
    _save_seen_ids(seen)
    logger.info("Saved %d new post IDs to seen store.", len(new_posts))

    # ── Step 4: sort by score so the best posts lead the digest ───────────────
    return sorted(new_posts, key=lambda p: p.score, reverse=True)