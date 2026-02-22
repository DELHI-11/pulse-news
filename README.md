# PULSE — Agentic AI News Intelligence

A **truly agentic AI** that automatically fetches real news daily, analyzes it with Claude, and publishes a beautiful briefing to your website — with zero manual effort.

---

## How It Works (Real Agentic Loop)

```
GitHub Actions (9 AM daily)
    ↓
agent.py wakes up automatically
    ↓
Fetches LIVE news from 16 RSS feeds (BBC, Reuters, TechCrunch, NYT, etc.)
    ↓
Filters out stories you've already seen (memory)
    ↓
Claude AI analyzes, ranks, and rewrites the top 8 stories
    ↓
Claude writes an editorial briefing paragraph
    ↓
Saves data.json → git push → GitHub Pages updates
    ↓
Your website shows fresh news ✅
```

---

## Setup (15 minutes)

### Step 1 — Fork & Clone
```bash
# Create a new GitHub repo and upload these files, then clone it
git clone https://github.com/YOUR-USERNAME/pulse-news
cd pulse-news
```

### Step 2 — Add Your API Key
In your GitHub repo:
1. Go to **Settings → Secrets and variables → Actions**
2. Click **New repository secret**
3. Name: `ANTHROPIC_API_KEY`
4. Value: your key from [console.anthropic.com](https://console.anthropic.com)

### Step 3 — Enable GitHub Pages
1. Go to **Settings → Pages**
2. Source: **Deploy from a branch**
3. Branch: `main` / folder: `/docs`
4. Click **Save**

Your website will be live at:
`https://YOUR-USERNAME.github.io/pulse-news`

### Step 4 — Enable GitHub Actions
1. Go to **Actions** tab in your repo
2. Click **"I understand my workflows, go ahead and enable them"**
3. The agent will now run automatically every day at **9:00 AM IST**

### Step 5 — Test It Now
```bash
# Run locally to test
pip install anthropic feedparser
export ANTHROPIC_API_KEY=sk-ant-...
python agent.py
```

Or trigger manually in GitHub: **Actions → Daily News Agent → Run workflow**

---

## Customize Your Topics

Edit `agent.py`, the `TOPICS` dictionary:

```python
TOPICS = {
    "AI & Technology": [...],
    "World Politics": [...],
    "Business & Finance": [...],
    "Science & Health": [...],
    # Add your own:
    "India": [
        "https://feeds.feedburner.com/NDTV-India-News",
        "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    ],
    "Crypto": [
        "https://cointelegraph.com/rss",
    ],
}
```

---

## Change the Schedule

Edit `.github/workflows/daily-agent.yml`:

```yaml
- cron: "30 3 * * *"   # 9:00 AM IST

# Examples:
# "0 3 * * *"   → 8:30 AM IST
# "30 1 * * *"  → 7:00 AM IST
# "0 9 * * *"   → 9:00 AM UTC / 2:30 PM IST
```

---

## File Structure

```
pulse-news/
├── agent.py                        # 🤖 The AI agent
├── requirements.txt                # Python dependencies
├── .github/
│   └── workflows/
│       └── daily-agent.yml         # ⏰ Scheduler (GitHub Actions)
└── docs/                           # 🌐 Website (GitHub Pages)
    ├── index.html                  # Beautiful news dashboard
    ├── data.json                   # Updated by agent daily
    └── history.json                # Agent memory (seen stories)
```

---

## Cost

- **GitHub Actions**: Free (2,000 minutes/month free tier — this uses ~2 min/day)
- **GitHub Pages**: Free
- **RSS feeds**: Free (no API key needed)
- **Claude API**: ~$0.01–0.03 per daily run (very cheap)

**Total: ~$0.30/month**

---

## Truly Agentic Features

| Feature | Description |
|---|---|
| **Autonomous execution** | Runs every day at 9 AM with no human trigger |
| **Real data** | Fetches live news from 16 RSS feeds |
| **Memory** | Remembers past stories, avoids repetition |
| **Multi-step reasoning** | Fetch → Filter → Rank → Summarize → Publish |
| **Self-healing** | If one feed fails, others continue |
| **Parallel fetching** | All feeds fetched simultaneously |
| **Editorial judgment** | Claude decides what's truly important |
