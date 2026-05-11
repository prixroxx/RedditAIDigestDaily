# AI Digest

A lightweight personal automation that collects the top AI posts from Reddit every day, summarises them with Gemini, and delivers a clean digest straight to your Telegram.

No subscriptions. No newsletters. No doom-scrolling. Just the signal.

---

## What it does

Every morning, AI Digest:

1. **Collects** hot posts from AI-focused subreddits (`r/MachineLearning`, `r/artificial`, `r/LocalLLaMA`, `r/singularity`, `r/OpenAI`) using Reddit's public JSON API — no API key required
2. **Filters** out low-quality posts (below a score threshold) and deduplicates against previously seen posts so you never get the same story twice
3. **Summarises** the remaining posts using Gemini 2.5 Flash, grouping them into thematic sections like *Model releases*, *Research*, *Tools & products*, and *Industry news*
4. **Delivers** the digest to your Telegram account as a formatted message with clickable links back to each post

---

## Project structure

```
ai-digest/
├── main.py            # Orchestrator — runs the full pipeline
├── collector.py       # Fetches posts from Reddit's public JSON endpoints
├── filter.py          # Score threshold + seen-ID deduplication
├── summarizer.py      # Gemini API call + prompt logic
├── formatter.py       # Prepares text for Telegram MarkdownV2
├── sender.py          # Delivers messages via python-telegram-bot
├── config.py          # Typed settings via pydantic-settings
├── .env               # Your credentials (not committed)
├── .env.example       # Template — copy this to .env
├── requirements.txt
└── data/
    ├── seen_ids.json  # Persisted dedup store (auto-created)
    └── last_digest.md # Last generated digest (debug aid)
```

---

## Prerequisites

- Python 3.11+
- A [Google AI Studio](https://aistudio.google.com/app/apikey) account (free Gemini API key)
- A Telegram account

---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/your-username/ai-digest.git
cd ai-digest

python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
```

Open `.env` and fill in the values:

```ini
REDDIT_USER_AGENT=ai-digest-bot/1.0 (by u/your_reddit_username)

GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_MAX_OUTPUT_TOKENS=2048

TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

#### Getting your Gemini API key

Go to [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) and create a free API key.

#### Getting your Telegram bot token and chat ID

1. Open Telegram and message `@BotFather`
2. Send `/newbot` and follow the prompts — copy the token you receive
3. Send any message to your new bot (e.g. "hi")
4. Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in your browser
5. Find `"chat":{"id": XXXXXXXXX}` — that number is your chat ID

### 4. Run

```bash
python main.py
```

You should receive the digest in Telegram within a couple of minutes.

---

## Scheduling

### Windows — Task Scheduler

1. Open **Task Scheduler** → *Create Basic Task*
2. Set trigger to **Daily** at your preferred time (e.g. 8:00 AM)
3. Action: **Start a program**
   - Program: `C:\path\to\ai-digest\venv\Scripts\python.exe`
   - Arguments: `main.py`
   - Start in: `C:\path\to\ai-digest`

### macOS / Linux — crontab

```bash
crontab -e
```

Add the following line to run at 8:00 AM daily:

```
0 8 * * * cd /path/to/ai-digest && venv/bin/python main.py >> data/cron.log 2>&1
```

---

## Configuration reference

All settings are in `.env` and mapped through `config.py`. Key options:

| Variable | Default | Description |
|---|---|---|
| `SUBREDDITS` | See config.py | Comma-separated list of subreddits to monitor |
| `POSTS_PER_SUBREDDIT` | `15` | How many posts to fetch per subreddit |
| `MIN_SCORE` | `50` | Minimum upvote score to include a post |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use for summarisation |
| `GEMINI_MAX_OUTPUT_TOKENS` | `2048` | Max length of the generated digest |

---

## How deduplication works

After each run, the IDs of all delivered posts are saved to `data/seen_ids.json` with a timestamp. On the next run, any post already in this file is skipped. Entries older than 7 days are automatically expired, so the file stays lean indefinitely.

---

## Tech stack

| Component | Library |
|---|---|
| HTTP requests | `httpx` |
| LLM summarisation | `google-genai` (Gemini 2.5 Flash) |
| Telegram delivery | `python-telegram-bot` |
| Config management | `pydantic-settings` |

---

## Limitations

- Reddit's public JSON API is rate-limited by IP. The collector adds a 1.5-second delay between requests to stay within limits — this makes the collection phase take 2–4 minutes depending on subreddit count.
- Telegram MarkdownV2 is strict about special characters. If formatting fails, `sender.py` automatically retries as plain text so the digest always arrives.
- Gemini 2.5 Flash has a generous free tier, but very high post volumes (100+ posts/day) may consume quota faster than expected.

---

## License

MIT