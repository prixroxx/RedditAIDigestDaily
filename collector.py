"""
collector.py — fetches top posts from configured subreddits using Reddit's
public JSON endpoints. No API key or authentication required.

Returns a list of RedditPost objects. Filtering (dedup, score) is handled
separately in filter.py so this module stays easy to test in isolation.
"""

import logging
import time
from dataclasses import dataclass

import httpx

from config import settings

logger = logging.getLogger(__name__)

# Reddit requires a descriptive User-Agent or it returns 429/403
HEADERS = {"User-Agent": settings.reddit_user_agent}

# Be polite — wait between requests to avoid IP rate limiting
REQUEST_DELAY_SECONDS = 1.5


@dataclass
class RedditPost:
    id: str
    subreddit: str
    title: str
    score: int
    url: str
    permalink: str
    selftext: str        # body text for text posts, empty for link posts
    flair: str | None
    num_comments: int
    top_comment: str     # text of the highest-upvoted top-level comment


def _fetch_json(url: str, params: dict | None = None) -> dict | None:
    """GET a JSON URL with a shared timeout and error handling."""
    try:
        response = httpx.get(url, headers=HEADERS, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        logger.error("HTTP %s fetching %s", exc.response.status_code, url)
    except httpx.RequestError as exc:
        logger.error("Request error fetching %s: %s", url, exc)
    return None


def _fetch_top_comment(permalink: str) -> str:
    """
    Fetch the highest-scoring top-level comment for a post.
    Reddit's JSON API returns [post_listing, comments_listing] for a post URL.
    """
    url = f"https://www.reddit.com{permalink}.json"
    data = _fetch_json(url, params={"limit": 10, "depth": 1, "sort": "top"})
    if not data or len(data) < 2:
        return ""
    try:
        comments = data[1]["data"]["children"]
        # Filter out "more" stubs and deleted comments
        valid = [
            c["data"] for c in comments
            if c["kind"] == "t1" and c["data"].get("body") not in (None, "[deleted]", "[removed]")
        ]
        if not valid:
            return ""
        top = max(valid, key=lambda c: c.get("score", 0))
        body = top["body"].strip()
        return body[:500] + "…" if len(body) > 500 else body
    except (KeyError, IndexError, TypeError) as exc:
        logger.debug("Could not parse comments for %s: %s", permalink, exc)
        return ""


def fetch_posts() -> list[RedditPost]:
    """
    Fetch hot posts from each configured subreddit using the public JSON API
    and return them as RedditPost objects.
    """
    posts: list[RedditPost] = []

    for sub_name in settings.subreddits:
        logger.info("Fetching from r/%s …", sub_name)
        url = f"https://www.reddit.com/r/{sub_name}/hot.json"
        data = _fetch_json(url, params={"limit": settings.posts_per_subreddit})

        if not data:
            logger.warning("No data returned for r/%s — skipping.", sub_name)
            time.sleep(REQUEST_DELAY_SECONDS)
            continue

        try:
            children = data["data"]["children"]
        except (KeyError, TypeError):
            logger.error("Unexpected JSON structure for r/%s", sub_name)
            time.sleep(REQUEST_DELAY_SECONDS)
            continue

        for child in children:
            p = child.get("data", {})
            # Skip pinned/stickied mod posts
            if p.get("stickied"):
                continue

            permalink = p.get("permalink", "")

            # Fetch top comment — small delay per post to stay within rate limits
            top_comment = ""
            if permalink:
                top_comment = _fetch_top_comment(permalink)
                time.sleep(REQUEST_DELAY_SECONDS)

            post = RedditPost(
                id=p.get("id", ""),
                subreddit=sub_name,
                title=p.get("title", ""),
                score=p.get("score", 0),
                url=p.get("url", ""),
                permalink=f"https://reddit.com{permalink}",
                selftext=(p.get("selftext") or "")[:800],
                flair=p.get("link_flair_text"),
                num_comments=p.get("num_comments", 0),
                top_comment=top_comment,
            )
            posts.append(post)
            logger.debug("  [%s] %s (score=%d)", sub_name, post.title[:60], post.score)

        time.sleep(REQUEST_DELAY_SECONDS)

    logger.info("Collected %d raw posts across %d subreddits.", len(posts), len(settings.subreddits))
    return posts