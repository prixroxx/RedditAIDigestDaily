"""
summarizer.py — sends filtered posts to Gemini and returns a formatted digest.

The prompt instructs Gemini to group posts thematically, write in a concise
newsletter style, and output clean Telegram-compatible MarkdownV2.

Uses the current google-genai SDK (google.genai), replacing the deprecated
google-generativeai package.
"""

import logging

from google import genai
from google.genai import types

from collector import RedditPost
from config import settings

logger = logging.getLogger(__name__)

# Maximum number of posts to send in a single prompt.
MAX_POSTS_IN_PROMPT = 30

SYSTEM_PROMPT = """\
You are an expert AI news curator. Your job is to read a list of Reddit posts \
from AI-focused subreddits and produce a concise, insightful daily digest.

Rules:
- Group posts into 3-5 thematic sections (e.g. "Model releases", "Research", \
"Tools & products", "Industry news", "Community discussion").
- Only include sections that have at least one post. Do not invent sections.
- For each post, write one or two sentences summarising what it is and why it matters.
- Highlight posts with very high scores or unusually interesting discussion.
- Do not copy titles verbatim — paraphrase meaningfully.
- Keep the total digest under 3500 characters so it fits in Telegram.
- Output plain text with the following structure exactly:

*AI Digest — {DATE}*

*{Section title}*
• [Post summary with a hyperlink to the post URL]

Repeat for each section. No preamble, no sign-off, no extra commentary.
Use Telegram MarkdownV2 formatting: bold = *text*, bullet = •, hyperlink = [text](url).
Escape any special characters (. ! - = + # { } ( ) |) that appear outside of \
formatting syntax with a backslash.\
"""


def _build_user_message(posts: list[RedditPost], date_str: str) -> str:
    """Serialise posts into a compact text block for the prompt."""
    lines = [f"Today's date: {date_str}\n"]
    for i, p in enumerate(posts[:MAX_POSTS_IN_PROMPT], 1):
        lines.append(f"[{i}] r/{p.subreddit} | score={p.score} | comments={p.num_comments}")
        lines.append(f"    Title: {p.title}")
        if p.flair:
            lines.append(f"    Flair: {p.flair}")
        if p.selftext:
            lines.append(f"    Body: {p.selftext[:300]}")
        if p.top_comment:
            lines.append(f"    Top comment: {p.top_comment[:300]}")
        lines.append(f"    URL: {p.permalink}")
        lines.append("")
    return "\n".join(lines)


def summarize(posts: list[RedditPost], date_str: str) -> str:
    """
    Call Gemini with the filtered post list and return the digest as a string.
    Raises RuntimeError if the API call fails.
    """
    if not posts:
        raise ValueError("summarize() called with an empty post list.")

    client = genai.Client(api_key=settings.gemini_api_key)
    user_message = _build_user_message(posts, date_str)

    logger.info(
        "Sending %d posts to Gemini (%s) …",
        min(len(posts), MAX_POSTS_IN_PROMPT),
        settings.gemini_model,
    )

    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=settings.gemini_max_output_tokens,
                temperature=0.4,
                top_p=0.9,
            ),
        )
        digest = response.text.strip()
        logger.info("Digest generated (%d chars).", len(digest))
        return digest

    except Exception as exc:
        raise RuntimeError(f"Gemini API call failed: {exc}") from exc