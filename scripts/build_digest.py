#!/usr/bin/env python3

import argparse
import html
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import feedparser


def read_feeds(path: Path) -> list[str]:
    if not path.exists():
        raise FileNotFoundError(f"Feed file not found: {path}")
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def published_timestamp(entry) -> float:
    parsed = getattr(entry, "published_parsed", None) or getattr(
        entry, "updated_parsed", None
    )
    if parsed:
        return datetime(*parsed[:6], tzinfo=timezone.utc).timestamp()
    return 0.0


def fetch_articles(feeds: list[str]) -> list[dict]:
    articles = []
    seen_urls = set()
    seen_titles = set()

    for feed_url in feeds:
        feed = feedparser.parse(feed_url)
        if feed.bozo and not getattr(feed, "entries", None):
            print(f"Warning: could not read feed {feed_url}", file=sys.stderr)
            continue

        for entry in feed.entries:
            title = getattr(entry, "title", "").strip()
            link = getattr(entry, "link", "").strip()
            if not title or not link:
                continue

            normalized_url = link.lower().rstrip("/")
            normalized_title = " ".join(title.lower().split())
            if normalized_url in seen_urls or normalized_title in seen_titles:
                continue

            seen_urls.add(normalized_url)
            seen_titles.add(normalized_title)
            source = getattr(feed.feed, "title", urlparse(feed_url).netloc)
            articles.append(
                {
                    "title": title,
                    "link": link,
                    "summary": getattr(entry, "summary", "").strip(),
                    "source": source or urlparse(feed_url).netloc,
                    "timestamp": published_timestamp(entry),
                }
            )

    return sorted(articles, key=lambda article: article["timestamp"], reverse=True)


def clean_summary(summary: str, limit: int = 220) -> str:
    text = " ".join(html.unescape(summary).split())
    text = re.sub(r"<[^>]+>", "", text)
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "\u2026"
    return text


def render_page(articles: list[dict], generated_at: datetime) -> str:
    date_label = generated_at.strftime("%A, %B %-d, %Y at %H:%M UTC")
    cards = []

    for article in articles:
        summary = clean_summary(article["summary"])
        summary_html = (
            f'<p class="summary">{html.escape(summary)}</p>' if summary else ""
        )
        cards.append(
            """
            <article>
              <p class="source">{source}</p>
              <h2><a href="{link}" rel="noopener noreferrer" target="_blank">{title}</a></h2>
              {summary}
            </article>
            """.format(
                source=html.escape(article["source"]),
                link=html.escape(article["link"], quote=True),
                title=html.escape(article["title"]),
                summary=summary_html,
            )
        )

    empty = (
        '<div class="empty"><h2>No stories available</h2>'
        "<p>The configured feeds could not be reached. Try again later.</p></div>"
        if not cards
        else ""
    )

    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="CHAPIA daily world news digest">
  <title>CHAPIA Daily News</title>
  <style>
    :root {{ color-scheme: light dark; --accent: #1677ff; --card: rgba(127,127,127,.10); }}
    * {{ box-sizing: border-box; }}
    body {{ max-width: 860px; margin: 0 auto; padding: 32px 20px 64px; font-family: system-ui, sans-serif; line-height: 1.55; }}
    header {{ border-bottom: 1px solid rgba(127,127,127,.35); margin-bottom: 24px; padding-bottom: 18px; }}
    h1 {{ margin: 0 0 6px; }}
    .updated {{ color: #777; margin: 0; }}
    article {{ background: var(--card); border-radius: 12px; margin: 14px 0; padding: 18px 20px; }}
    article h2 {{ font-size: 1.12rem; line-height: 1.35; margin: 4px 0 8px; }}
    article a {{ color: var(--accent); text-decoration-thickness: 1.5px; }}
    .source {{ color: #777; font-size: .78rem; font-weight: 700; letter-spacing: .04em; margin: 0; text-transform: uppercase; }}
    .summary {{ margin: 0; }}
    .empty {{ border: 1px dashed #777; border-radius: 12px; padding: 20px; }}
  </style>
</head>
<body>
  <header>
    <h1>CHAPIA Daily News</h1>
    <p class="updated">Generated {date_label}</p>
  </header>
  <main>{cards}{empty}</main>
</body>
</html>
""".format(
        date_label=html.escape(date_label),
        cards="".join(cards),
        empty=empty,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the CHAPIA daily news page")
    parser.add_argument("--feeds", type=Path, default=Path("feeds.txt"))
    parser.add_argument("--output", type=Path, default=Path("docs"))
    args = parser.parse_args()

    try:
        feeds = read_feeds(args.feeds)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1

    articles = fetch_articles(feeds)
    generated_at = datetime.now(timezone.utc)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "index.html").write_text(
        render_page(articles, generated_at), encoding="utf-8"
    )
    (args.output / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Generated {args.output / 'index.html'} with {len(articles)} stories")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
