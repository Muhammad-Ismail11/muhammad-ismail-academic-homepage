"""Safely refresh publication metadata from a Google Scholar profile.

The script intentionally performs one delayed request to the public profile
publication list. If Scholar blocks the request, it keeps the existing
data/publications.json file so manual ranking fields are not lost.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError as exc:  # pragma: no cover - exercised before deps install
    print(
        "Missing dependencies. Activate the virtual environment and run "
        "python -m pip install -r requirements.txt",
        file=sys.stderr,
    )
    raise SystemExit(1) from exc


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PUBLICATIONS_PATH = DATA_DIR / "publications.json"
PROFILE_LINKS_PATH = DATA_DIR / "profile_links.json"

AUTO_FIELDS = ["title", "authors", "venue", "year", "citations", "link"]
MANUAL_FIELDS = [
    "enhanced_display_title",
    "doi",
    "quartile",
    "citescore",
    "impact_factor",
    "core_rank",
    "author_role",
    "contribution_note",
]

DEFAULT_SCHOLAR_URL = "https://scholar.google.com/citations?user=zbOWRgkAAAAJ&hl=en"
BLOCK_MARKERS = (
    "our systems have detected unusual traffic",
    "/sorry/",
    "recaptcha",
    "captcha",
    "unusual traffic from your computer network",
)


class ScholarBlockedError(RuntimeError):
    """Raised when Google Scholar refuses automated access."""


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{path} is not valid JSON: {exc}") from exc


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def publication_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        pubs = payload.get("publications", [])
        if isinstance(pubs, list):
            return [item for item in pubs if isinstance(item, dict)]
    return []


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def parse_int(value: str | None) -> int:
    text = clean_text(value)
    match = re.search(r"\d+", text)
    return int(match.group(0)) if match else 0


def scholar_url_from_profile(profile_url: str) -> str:
    parsed = urlparse(profile_url)
    query = parse_qs(parsed.query)
    user = query.get("user", [""])[0]
    if not user:
        raise ValueError("Google Scholar profile URL must include a user= parameter.")
    params = {
        "hl": query.get("hl", ["en"])[0],
        "user": user,
        "view_op": "list_works",
        "sortby": "pubdate",
        "pagesize": "100",
    }
    return f"https://scholar.google.com/citations?{urlencode(params)}"


def fetch_profile_html(profile_url: str, delay_seconds: float) -> str:
    url = scholar_url_from_profile(profile_url)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0 Safari/537.36 academic-homepage-updater/1.0"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }
    time.sleep(delay_seconds)
    response = requests.get(url, headers=headers, timeout=25)
    html = response.text or ""
    lowered = html.lower()
    if response.status_code in {403, 429, 503} or any(marker in lowered for marker in BLOCK_MARKERS):
        raise ScholarBlockedError(
            f"Google Scholar blocked or challenged the request (HTTP {response.status_code})."
        )
    response.raise_for_status()
    return html


def parse_scholar_publications(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "lxml")
    rows = soup.select("tr.gsc_a_tr")
    publications: list[dict[str, Any]] = []

    for row in rows:
        title_link = row.select_one("a.gsc_a_at")
        if not title_link:
            continue
        title = clean_text(title_link.get_text(" ", strip=True))
        if not title:
            continue

        grey_fields = [clean_text(node.get_text(" ", strip=True)) for node in row.select(".gs_gray")]
        authors = grey_fields[0] if grey_fields else ""
        venue = grey_fields[1] if len(grey_fields) > 1 else ""
        year_node = row.select_one(".gsc_a_y")
        citation_node = row.select_one(".gsc_a_c a") or row.select_one(".gsc_a_c")
        year = clean_text(year_node.get_text(" ", strip=True) if year_node else "")
        citations = parse_int(citation_node.get_text(" ", strip=True) if citation_node else "")
        href = title_link.get("href") or ""
        link = urljoin("https://scholar.google.com", href) if href else ""

        publications.append(
            {
                "title": title,
                "authors": authors,
                "venue": venue,
                "year": year,
                "citations": citations,
                "link": link,
            }
        )

    if not publications:
        raise RuntimeError("No publication rows were found in the Scholar profile HTML.")
    return publications


def infer_author_role(authors: str) -> str:
    lowered = authors.lower().strip()
    if lowered.startswith(("m ismail", "muhammad ismail")):
        return "First author"
    if "ismail" in lowered:
        return "Co-author"
    return ""


def with_defaults(publication: dict[str, Any]) -> dict[str, Any]:
    normalized = {field: publication.get(field, "") for field in AUTO_FIELDS}
    normalized["citations"] = parse_int(str(normalized.get("citations", "")))

    for field in MANUAL_FIELDS:
        normalized[field] = publication.get(field, "")
    if not normalized["enhanced_display_title"]:
        normalized["enhanced_display_title"] = normalized["title"]
    if not normalized["author_role"]:
        normalized["author_role"] = infer_author_role(str(normalized.get("authors", "")))
    return normalized


def merge_publications(existing: list[dict[str, Any]], fetched: list[dict[str, Any]]) -> list[dict[str, Any]]:
    existing_by_title = {
        normalize_title(str(pub.get("title", ""))): with_defaults(pub)
        for pub in existing
        if normalize_title(str(pub.get("title", "")))
    }

    merged: list[dict[str, Any]] = []
    seen: set[str] = set()

    for fetched_pub in fetched:
        key = normalize_title(str(fetched_pub.get("title", "")))
        if not key:
            continue
        old_pub = existing_by_title.get(key, {})
        new_pub = with_defaults({**old_pub, **{field: fetched_pub.get(field, "") for field in AUTO_FIELDS}})
        for field in MANUAL_FIELDS:
            if field in old_pub:
                new_pub[field] = old_pub[field]
        if not new_pub["enhanced_display_title"]:
            new_pub["enhanced_display_title"] = new_pub["title"]
        merged.append(new_pub)
        seen.add(key)

    for key, old_pub in existing_by_title.items():
        if key not in seen:
            preserved = with_defaults(old_pub)
            preserved.setdefault("not_seen_in_latest_scholar_fetch", True)
            merged.append(preserved)

    return merged


def profile_url() -> str:
    links = read_json(PROFILE_LINKS_PATH, {})
    if isinstance(links, dict):
        return links.get("google_scholar") or DEFAULT_SCHOLAR_URL
    return DEFAULT_SCHOLAR_URL


def load_manual_import(path: Path) -> list[dict[str, Any]]:
    payload = read_json(path, [])
    pubs = publication_list(payload)
    if not pubs:
        raise RuntimeError(f"No publications found in manual import file: {path}")
    return [with_defaults(pub) for pub in pubs]


def save_publications(publications: list[dict[str, Any]], source: str, source_url: str, status: str) -> None:
    payload = {
        "source": source,
        "source_url": source_url,
        "last_updated": date.today().isoformat(),
        "fetch_status": status,
        "manual_fallback_note": (
            "If Google Scholar blocks automated access, edit this file manually and run "
            "python scripts/build_site.py. Manual fields are preserved by scripts/update_scholar.py."
        ),
        "publications": publications,
    }
    write_json(PUBLICATIONS_PATH, payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Update publications from Google Scholar.")
    parser.add_argument(
        "--manual-json",
        type=Path,
        help="Merge publications from a manually exported JSON file instead of fetching Scholar.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="Seconds to wait before the Scholar request. Default: 3.0",
    )
    args = parser.parse_args()

    existing_payload = read_json(PUBLICATIONS_PATH, {})
    existing_publications = publication_list(existing_payload)
    source_url = profile_url()

    try:
        if args.manual_json:
            fetched = load_manual_import(args.manual_json)
            source = f"manual_import:{args.manual_json}"
            status = "manual import succeeded"
        else:
            html = fetch_profile_html(source_url, args.delay)
            fetched = parse_scholar_publications(html)
            source = "google_scholar"
            status = "automatic fetch succeeded"

        merged = merge_publications(existing_publications, fetched)
        save_publications(merged, source, source_url, status)
        print(f"Saved {len(merged)} publications to {PUBLICATIONS_PATH}")
        return 0
    except ScholarBlockedError as exc:
        print(f"Scholar automatic update skipped: {exc}")
        print("Manual fallback: edit data/publications.json directly, then run python scripts/build_site.py")
        if not PUBLICATIONS_PATH.exists():
            save_publications([], "manual_fallback", source_url, str(exc))
        return 0
    except Exception as exc:
        print(f"Scholar update failed: {exc}", file=sys.stderr)
        print("Existing publication data was left in place.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
