"""Simple scraper scaffold.

Usage:
    python scraper.py --url 'https://example.com'
"""

import argparse
import sys
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "ffp-scraper-demo/1.0 (+https://example.com)"
}


def fetch(url: str, timeout: int = 10) -> Optional[str]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        print(f"Request failed: {e}", file=sys.stderr)
        return None


def parse_example(html: str) -> dict:
    """Parse a page and return a small dict of example data."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    headings = [h.get_text(strip=True) for h in soup.find_all(['h1','h2'])]
    return {"title": title, "headings": headings}


def main() -> int:
    parser = argparse.ArgumentParser(description="ffp scraper demo")
    parser.add_argument("--url", required=True, help="URL to scrape")
    args = parser.parse_args()

    html = fetch(args.url)
    if not html:
        return 1

    data = parse_example(html)
    print("Parsed data:")
    print(data)

    # polite pause if used in loops
    time.sleep(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
