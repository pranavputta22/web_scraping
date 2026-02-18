import argparse, json, re, time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()

def fetch_html(url: str, timeout: int = 10) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; InternshipScraper/1.0; +class-project)"
    }
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.text

def extract_links_generic(soup: BeautifulSoup, base_url: str, limit: int):
    """
    Generic “best effort” extraction for evidence:
    - collects <a> tags that look like job links
    - grabs text as title; URL as posting_url
    This is not perfect, but it produces real, demonstrable output on many sites.
    """
    results = []
    seen = set()

    for a in soup.select("a[href]"):
        href = a.get("href", "")
        text = clean_text(a.get_text())
        if not text or len(text) < 8:
            continue

        # heuristic
        if not any(k in href.lower() for k in ["job", "career", "position", "opening", "apply", "posting", "req"]):
            continue

        full = urljoin(base_url, href)
        if full in seen:
            continue
        seen.add(full)

        results.append({
            "title": text[:120],
            "company": None,
            "location": None,
            "posting_url": full,
            "source_url": base_url,
            "method": "static_requests_bs4",
        })

        if len(results) >= limit:
            break

    return results

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default="scraper/output/jobs.json")
    ap.add_argument("--sleep", type=float, default=0.0)
    args = ap.parse_args()

    if args.sleep:
        time.sleep(args.sleep)

    html = fetch_html(args.url)
    soup = BeautifulSoup(html, "lxml")
    jobs = extract_links_generic(soup, args.url, args.limit)

    print(f"Static scrape: extracted {len(jobs)} items from {args.url}")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2)
    print(f"Wrote {args.out}")

if __name__ == "__main__":
    main()
