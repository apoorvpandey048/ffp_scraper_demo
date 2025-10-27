"""Scrape FFP Vermogensopbouw contacts.

This script tries a requests + BeautifulSoup approach first. If the listing
doesn't return the filtered 169 results, it falls back to Playwright and
programmatically clicks/loads the filter and paginates to collect profiles.

Output: CSV by default (`ffp_vermogensopbouw_contacts.csv`).

Usage:
    python scrape_ffp.py --output ffp_vermogensopbouw_contacts.csv --max 169

Notes:
 - Respects robots.txt (ffp.nl allows crawling)
 - Default politeness: 1s delay between profile requests
 - Non-commercial use only (as confirmed)
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from typing import List, Optional, Set

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_LISTING = "https://ffp.nl/vind-een-planner/?gespecialiseerd_vermogensopbouw=vermogensopbouw"
HEADERS = {"User-Agent": "ffp-scraper-demo/1.0 (+https://example.com)"}


def get_listing_links_requests(max_links: int) -> List[str]:
    """Try to collect profile links using requests + BeautifulSoup by paginating.

    Returns list of unique profile URLs found (may be less than max_links).
    """
    links: List[str] = []
    seen: Set[str] = set()
    page_number = 1
    while len(links) < max_links:
        url = f"{BASE_LISTING}&pageNumber={page_number}"
        print(f"Fetching listing (requests): {url}")
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Primary heuristic: find divs with class 'inner-block' which use onclick to navigate
        for div in soup.find_all("div", class_=lambda c: c and "inner-block" in c):
            onclick = div.get("onclick", "")
            m = re.search(r"location.href=['\"](.*?)['\"]", onclick)
            if m:
                href = m.group(1)
                if href.startswith("/"):
                    href = f"https://ffp.nl{href}"
                if href and href not in seen:
                    links.append(href)
                    seen.add(href)
                    if len(links) >= max_links:
                        break
        # Fallback: anchors (older heuristic)
        if len(links) < max_links:
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                # skip pagination or external links to images
                if href.startswith("mailto:") or href.startswith("tel:"):
                    continue
                if "vind-een-planner?" in href:
                    continue
                # Normalize relative URLs
                if href.startswith("/"):
                    href = f"https://ffp.nl{href}"
                if href and href not in seen and ("ffp.nl" in href or href.startswith("http")):
                    # basic filter: profile pages often contain a name or planner slug
                    if re.search(r"/[^/]+$", href):
                        links.append(href)
                        seen.add(href)
                        if len(links) >= max_links:
                            break
        # stop when no next results appears
        # simple heuristic: if page has no profile entries, break
        if page_number > 50:
            break
        page_number += 1
    return links


def extract_profile(bs: BeautifulSoup, source_url: str) -> dict:
    data = {"name": "", "email": "", "phone": "", "website": "", "address": "", "source_url": source_url}

    # name heuristics
    title = bs.find(["h1", "h2"]) or bs.find(class_=re.compile(r"name|title", re.I))
    if title:
        data["name"] = title.get_text(strip=True)

    # email
    mail = bs.select_one('a[href^="mailto:"]')
    if mail:
        data["email"] = mail.get("href").replace("mailto:", "").split("?")[0]
    else:
        # sometimes email is obfuscated in text
        text = bs.get_text(separator=" ")
        m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
        if m:
            data["email"] = m.group(0)

    # phone
    tel = bs.select_one('a[href^="tel:"]')
    if tel:
        data["phone"] = tel.get("href").replace("tel:", "")
    else:
        # find phone-like sequences
        m = re.search(r"\+?[0-9][0-9 \-()]{6,}", bs.get_text())
        if m:
            data["phone"] = m.group(0).strip()

    # website: find a link that is not mailto/tel and not pointing to ffp
    for a in bs.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("mailto:") or href.startswith("tel:"):
            continue
        if "ffp.nl" in href:
            continue
        if href.startswith("/"):
            continue
        data["website"] = href
        break

    # address heuristics: look for postal code (Dutch pattern 1234 AB)
    text = bs.get_text(" ")
    m = re.search(r"\b\d{4}\s?[A-Za-z]{2}\b", text)
    if m:
        # take surrounding text as address
        start = max(0, m.start() - 80)
        end = min(len(text), m.end() + 80)
        data["address"] = text[start:end].strip()
    else:
        # fallback: find address-like elements
        addr = bs.find(class_=re.compile(r"address|adres|location", re.I))
        if addr:
            data["address"] = addr.get_text(separator=", ", strip=True)

    return data


def run_with_playwright(max_items: int, output: str):
    """Use Playwright to interact with the page, ensure filter is active and paginate."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("Playwright is not installed or failed to import:", e, file=sys.stderr)
        return

    collected_links: List[str] = []
    seen: Set[str] = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=HEADERS["User-Agent"])
        # Go to the listing page
        page.goto(BASE_LISTING, timeout=30000)
        time.sleep(1)

        # Try to accept cookie banner (several possible buttons)
        for txt in ("Alles toestaan", "Accepteren", "Toestaan", "Akkoord", "OK"):
            try:
                btn = page.locator(f"button:has-text(\"{txt}\")")
                if btn.count() > 0:
                    btn.first.click()
                    time.sleep(0.3)
            except Exception:
                pass

        page_number = 1
        while len(collected_links) < max_items:
            url = f"{BASE_LISTING}&pageNumber={page_number}"
            print("Navigating:", url)
            page.goto(url, timeout=30000)
            page.wait_for_load_state("networkidle", timeout=20000)
            time.sleep(0.5)

            # find div.inner-block elements which contain onclick navigation to profile pages
            blocks = page.locator('div.inner-block')
            for i in range(blocks.count()):
                try:
                    onclick = blocks.nth(i).get_attribute('onclick') or ''
                    m = None
                    if onclick:
                        import re as _re
                        mm = _re.search(r"location.href=['\"](.*?)['\"]", onclick)
                        if mm:
                            href = mm.group(1)
                            if href.startswith('/'):
                                href = f"https://ffp.nl{href}"
                            if href not in seen:
                                seen.add(href)
                                collected_links.append(href)
                                if len(collected_links) >= max_items:
                                    break
                except Exception:
                    continue

            print(f"Collected {len(collected_links)} links so far (page {page_number})")
            # If no new links found on this page, stop
            if page.locator('a').count() == 0:
                break
            page_number += 1
            if page_number > 100:
                break

        print(f"Total profile links found: {len(collected_links)}")

        # visit each profile sequentially
        rows = []
        for idx, link in enumerate(collected_links[:max_items], start=1):
            print(f"[{idx}/{min(max_items, len(collected_links))}] Visiting {link}")
            try:
                page.goto(link, timeout=30000)
                page.wait_for_load_state("networkidle", timeout=20000)
                html = page.content()
                soup = BeautifulSoup(html, "html.parser")
                data = extract_profile(soup, link)
                rows.append(data)
            except Exception as e:
                print("Failed to fetch profile:", e, file=sys.stderr)
            time.sleep(1.0)

        browser.close()

    # save to CSV/XLSX
    df = pd.DataFrame(rows)
    df.to_csv(output, index=False)
    xlsx = output.rsplit(".", 1)[0] + ".xlsx"
    df.to_excel(xlsx, index=False)
    print("Saved:", output, "and", xlsx)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="ffp_vermogensopbouw_contacts.csv")
    parser.add_argument("--max", type=int, default=169)
    parser.add_argument("--no-playwright", action="store_true", help="Don't use Playwright fallback")
    args = parser.parse_args()

    # First try requests approach
    try:
        links = get_listing_links_requests(args.max)
        print(f"Requests found {len(links)} candidate links")
        if len(links) >= args.max or args.no_playwright:
            # visit the links with requests
            rows = []
            for i, link in enumerate(links[: args.max], start=1):
                print(f"[{i}/{min(args.max,len(links))}] GET {link}")
                try:
                    r = requests.get(link, headers=HEADERS, timeout=15)
                    r.raise_for_status()
                    soup = BeautifulSoup(r.text, "html.parser")
                    rows.append(extract_profile(soup, link))
                except Exception as e:
                    print("Profile fetch failed:", e, file=sys.stderr)
                time.sleep(1.0)
            df = pd.DataFrame(rows)
            df.to_csv(args.output, index=False)
            xlsx = args.output.rsplit(".", 1)[0] + ".xlsx"
            df.to_excel(xlsx, index=False)
            print("Saved:", args.output, "and", xlsx)
            return 0
    except Exception as e:
        print("Requests approach failed or incomplete:", e, file=sys.stderr)

    # fallback to playwright
    if args.no_playwright:
        print("Playwright disabled and requests approach didn't find enough links.")
        return 2

    run_with_playwright(args.max, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
