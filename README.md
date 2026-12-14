# CHAPIA Daily News

A scheduled daily news digest published through GitHub Pages.

The generator aggregates configurable RSS feeds, removes duplicate stories,
sorts the remaining articles by published date, and creates a static HTML
page in `docs/`.

## Run locally

```bash
python -m pip install -r requirements.txt
python scripts/build_digest.py
python -m http.server 8000 --directory docs
```

Open `http://localhost:8000`.

## Configure sources

Add or remove RSS/Atom feed URLs in `feeds.txt`. Each line is one feed.

## Automation

The GitHub Actions workflow runs every day at 06:00 UTC and can also be
started manually. It regenerates the digest, commits changes, and deploys
`docs/` to GitHub Pages.
