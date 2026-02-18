import argparse, json, time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

def get_rendered_html(url: str, wait_ms: int = 2000) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(wait_ms)
        html = page.content()
        browser.close()
        return html

def extract_links_generic(soup: BeautifulSoup, base_url: str, limit: int):
    from urllib.parse import urljoin
    import re

    def clean_text(s: str) -> str:
        return re.sub(r"\s+", " ", s or "").strip()

    results, seen = [], set()
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        text = clean_text(a.get_text())
        if not text or len(text) < 8:
            continue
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
            "method": "dynamic_playwright_bs4",
        })
        if len(results) >= limit:
            break
    return results

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default="scraper/output/jobs.json")
    ap.add_argument("--wait-ms", type=int, default=2000)
    args = ap.parse_args()

    html = get_rendered_html(args.url, wait_ms=args.wait_ms)
    soup = BeautifulSoup(html, "lxml")
    jobs = extract_links_generic(soup, args.url, args.limit)

    print(f"Dynamic scrape: extracted {len(jobs)} items from {args.url}")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2)
    print(f"Wrote {args.out}")

if __name__ == "__main__":
    main()
