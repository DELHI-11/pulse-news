"""
PULSE News Agent
================
A truly agentic AI news system that:
1. Fetches real live news from RSS feeds
2. Uses Claude AI to analyze, rank, and summarize
3. Writes a JSON data file consumed by the website
4. Runs automatically via GitHub Actions every day at 9 AM
"""

import anthropic
import feedparser
import json
import os
import re
import hashlib
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

# ─── CONFIG ───────────────────────────────────────────────────────────────────

TOPICS = {
    "AI & Technology": [
        "https://feeds.feedburner.com/TechCrunch",
        "https://www.wired.com/feed/rss",
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://www.technologyreview.com/feed/",
    ],
    "World Politics": [
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        "https://www.aljazeera.com/xml/rss/all.xml",
        "https://feeds.reuters.com/reuters/worldNews",
    ],
    "Business & Finance": [
        "https://feeds.bloomberg.com/markets/news.rss",
        "https://www.ft.com/rss/home",
        "https://feeds.reuters.com/reuters/businessNews",
        "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
    ],
    "Science & Health": [
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Health.xml",
        "https://www.sciencedaily.com/rss/top/science.xml",
        "https://feeds.reuters.com/reuters/scienceNews",
    ],
}

MAX_ARTICLES_PER_FEED = 5
MAX_ARTICLES_TO_ANALYZE = 30
OUTPUT_FILE = "docs/data.json"
HISTORY_FILE = "docs/history.json"


# ─── STEP 1: FETCH REAL NEWS FROM RSS ─────────────────────────────────────────

def fetch_feed(url: str, topic: str) -> list[dict]:
    """Fetch and parse a single RSS feed."""
    try:
        feed = feedparser.parse(url)
        articles = []
        for entry in feed.entries[:MAX_ARTICLES_PER_FEED]:
            title = entry.get("title", "").strip()
            summary = entry.get("summary", entry.get("description", "")).strip()
            # Strip HTML tags from summary
            summary = re.sub(r"<[^>]+>", "", summary)[:500]
            link = entry.get("link", "")
            published = entry.get("published", entry.get("updated", ""))
            source = feed.feed.get("title", url.split("/")[2])

            if title and len(title) > 10:
                articles.append({
                    "title": title,
                    "summary": summary,
                    "link": link,
                    "source": source,
                    "topic": topic,
                    "published": published,
                    "id": hashlib.md5(title.encode()).hexdigest()[:8],
                })
        print(f"  ✓ {source}: {len(articles)} articles")
        return articles
    except Exception as e:
        print(f"  ✗ Failed {url}: {e}")
        return []


def fetch_all_news() -> list[dict]:
    """Fetch news from all feeds in parallel."""
    print("\n📡 STEP 1: Fetching live news from RSS feeds...")
    all_articles = []

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {}
        for topic, feeds in TOPICS.items():
            for url in feeds:
                f = executor.submit(fetch_feed, url, topic)
                futures[f] = (url, topic)

        for future in as_completed(futures):
            articles = future.result()
            all_articles.extend(articles)

    # Deduplicate by title similarity
    seen_titles = set()
    unique = []
    for a in all_articles:
        key = a["title"][:50].lower()
        if key not in seen_titles:
            seen_titles.add(key)
            unique.append(a)

    print(f"\n  → {len(unique)} unique articles fetched total")
    return unique


# ─── STEP 2: LOAD HISTORY (AVOID REPEATS) ─────────────────────────────────────

def load_history() -> set:
    """Load IDs of previously reported stories."""
    try:
        with open(HISTORY_FILE, "r") as f:
            data = json.load(f)
            return set(data.get("seen_ids", []))
    except Exception:
        return set()


def save_history(seen_ids: set, new_ids: list):
    """Save updated history, keeping last 500 IDs."""
    all_ids = list(seen_ids | set(new_ids))[-500:]
    os.makedirs("docs", exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump({"seen_ids": all_ids, "updated": datetime.now(timezone.utc).isoformat()}, f)


# ─── STEP 3: CLAUDE AI ANALYSIS ───────────────────────────────────────────────

def analyze_with_claude(articles: list[dict]) -> list[dict]:
    """Use Claude to select, rank, and enrich the most important stories."""
    print("\n🤖 STEP 2: Claude AI analyzing and ranking stories...")

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    # Build article list for Claude
    article_list = "\n\n".join([
        f"[{i+1}] TOPIC: {a['topic']}\nSOURCE: {a['source']}\nTITLE: {a['title']}\nSUMMARY: {a['summary'][:300]}"
        for i, a in enumerate(articles[:MAX_ARTICLES_TO_ANALYZE])
    ])

    today = datetime.now().strftime("%A, %B %d, %Y")

    prompt = f"""You are a world-class news intelligence analyst. Today is {today}.

Below are {min(len(articles), MAX_ARTICLES_TO_ANALYZE)} real news articles fetched from top sources right now.

YOUR TASK:
1. Select the 8 most important, newsworthy stories
2. Prioritize: global impact, novelty, significance across topics
3. Avoid duplicates (same story from different sources = pick the best one)
4. Write a compelling, clear summary for each (2-3 sentences, explain WHY it matters)
5. Assign an importance score 1-100

ARTICLES:
{article_list}

Return ONLY a valid JSON array, no markdown, no explanation:
[
  {{
    "article_index": 1,
    "headline": "Sharp rewritten headline (more compelling than original)",
    "category": "AI & Technology",
    "summary": "Clear 2-3 sentence summary explaining what happened and why it matters globally.",
    "importance": 92,
    "source": "TechCrunch",
    "region": "Global",
    "insight": "One sentence: the deeper implication or why this story matters long-term."
  }}
]

Category must be one of: AI & Technology, World Politics, Business & Finance, Science & Health"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=3000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"```json|```", "", raw).strip()

    try:
        selected = json.loads(raw)
    except Exception:
        match = re.search(r"\[[\s\S]*\]", raw)
        if match:
            selected = json.loads(match.group())
        else:
            raise ValueError("Claude returned unparseable response")

    # Enrich with original article links
    enriched = []
    for item in selected:
        idx = item.get("article_index", 1) - 1
        if 0 <= idx < len(articles):
            item["link"] = articles[idx].get("link", "")
            item["original_title"] = articles[idx].get("title", "")
            item["published"] = articles[idx].get("published", "")
        enriched.append(item)

    print(f"  → Claude selected {len(enriched)} top stories")
    return enriched


# ─── STEP 4: GENERATE DAILY BRIEFING TEXT ─────────────────────────────────────

def generate_briefing(stories: list[dict]) -> str:
    """Generate a short editorial briefing paragraph."""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    headlines = "\n".join([f"- {s['headline']}" for s in stories])
    today = datetime.now().strftime("%A, %B %d, %Y")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{"role": "user", "content": f"""Today is {today}. Write a 2-sentence editor's briefing that captures the overall mood/theme of today's top news. Be authoritative, like a senior editor at a major newspaper. Do not list stories, just give the overall picture.

Today's top headlines:
{headlines}

Return only the 2-sentence briefing, nothing else."""}]
    )

    return response.content[0].text.strip()


# ─── STEP 5: WRITE OUTPUT ─────────────────────────────────────────────────────

def write_output(stories: list[dict], briefing: str):
    """Write the final JSON data file for the website."""
    os.makedirs("docs", exist_ok=True)

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generated_at_local": datetime.now().strftime("%B %d, %Y at %I:%M %p"),
        "briefing": briefing,
        "story_count": len(stories),
        "stories": stories,
    }

    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✅ STEP 4: Written {len(stories)} stories to {OUTPUT_FILE}")


# ─── MAIN AGENT LOOP ──────────────────────────────────────────────────────────

def run():
    print("=" * 60)
    print("  PULSE NEWS AGENT — Starting Daily Run")
    print(f"  {datetime.now().strftime('%A, %B %d, %Y at %I:%M %p')}")
    print("=" * 60)

    # 1. Fetch live news
    articles = fetch_all_news()
    if not articles:
        print("❌ No articles fetched. Exiting.")
        return

    # 2. Filter out seen stories
    seen_ids = load_history()
    fresh = [a for a in articles if a["id"] not in seen_ids]
    print(f"\n🔍 STEP 1b: {len(fresh)} fresh articles (filtered {len(articles)-len(fresh)} seen before)")
    if not fresh:
        fresh = articles  # If all seen, use all anyway

    # 3. Claude analysis
    stories = analyze_with_claude(fresh)

    # 4. Generate briefing
    print("\n✍️  STEP 3: Generating editorial briefing...")
    briefing = generate_briefing(stories)
    print(f"  → \"{briefing[:80]}...\"")

    # 5. Save history
    new_ids = [a["id"] for a in fresh[:MAX_ARTICLES_TO_ANALYZE]]
    save_history(seen_ids, new_ids)

    # 6. Write output
    write_output(stories, briefing)

    print("\n🎉 Agent run complete!")
    print("=" * 60)


if __name__ == "__main__":
    run()
