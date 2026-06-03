"""Refresh public profile data from the Deakin Expert Profile page."""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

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
PROFILE_LINKS_PATH = DATA_DIR / "profile_links.json"
DEAKIN_PATH = DATA_DIR / "deakin_profile.json"

DEFAULT_DEAKIN_URL = "https://experts.deakin.edu.au/69200-muhammad-ismail"
DEFAULT_SUMMARY = (
    "My research focuses on intelligent, secure, and optimized connected systems, including "
    "UAV-assisted vehicular communication and distributed electric vehicle coordination for smart grids."
)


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


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def profile_url() -> str:
    links = read_json(PROFILE_LINKS_PATH, {})
    if isinstance(links, dict):
        return links.get("deakin") or DEFAULT_DEAKIN_URL
    return DEFAULT_DEAKIN_URL


def fetch_deakin_html(url: str, delay_seconds: float = 2.0) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0 Safari/537.36 academic-homepage-updater/1.0"
        ),
        "Accept-Language": "en-AU,en;q=0.9",
    }
    time.sleep(delay_seconds)
    response = requests.get(url, headers=headers, timeout=25)
    response.raise_for_status()
    return response.text or ""


def parse_json_ld(soup: BeautifulSoup) -> dict[str, Any]:
    for node in soup.select('script[type="application/ld+json"]'):
        raw = node.string or node.get_text()
        if not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        candidates = payload if isinstance(payload, list) else [payload]
        for item in candidates:
            if isinstance(item, dict) and item.get("@type") in {"Person", "ProfilePage"}:
                return item
            if isinstance(item, dict) and isinstance(item.get("@graph"), list):
                for graph_item in item["@graph"]:
                    if isinstance(graph_item, dict) and graph_item.get("@type") in {"Person", "ProfilePage"}:
                        return graph_item
    return {}


def text_lines(soup: BeautifulSoup) -> list[str]:
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return [clean_text(line) for line in soup.get_text("\n").splitlines() if clean_text(line)]


def extract_section(lines: list[str], heading: str) -> str:
    start = None
    for index, line in enumerate(lines):
        if line.upper() == heading.upper():
            start = index + 1
            break
    if start is None:
        return ""

    chunks: list[str] = []
    for line in lines[start:]:
        if line.isupper() and len(line.split()) <= 8:
            break
        if line.lower() in {"deakin university current appointment", "academic positions", "degrees"}:
            break
        chunks.append(line)
    return clean_text(" ".join(chunks))


def first_meta(soup: BeautifulSoup, *selectors: str) -> str:
    for selector in selectors:
        node = soup.select_one(selector)
        if node and node.get("content"):
            return clean_text(node.get("content"))
    return ""


def find_title(lines: list[str], fallback: str) -> str:
    ignored = {"image", "profile page", "muhammad ismail", "mr", "dr"}
    preferred_terms = ("researcher", "phd", "graduate", "information technology")
    for line in lines[:40]:
        lowered = line.lower()
        if lowered in ignored:
            continue
        if any(term in lowered for term in preferred_terms):
            return line
    return fallback


def find_affiliation(lines: list[str], fallback: str) -> str:
    for line in lines[:80]:
        lowered = line.lower()
        if "faculty" in lowered or "school of" in lowered or "deakin university" in lowered:
            return line
    return fallback


def extract_publications(soup: BeautifulSoup) -> list[dict[str, str]]:
    publications: list[dict[str, str]] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = str(anchor.get("href", ""))
        title = clean_text(anchor.get_text(" ", strip=True))
        if not title or len(title) < 12:
            continue
        if "publication" not in href.lower() and "research-output" not in href.lower():
            continue
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        publications.append({"title": title, "link": requests.compat.urljoin(DEFAULT_DEAKIN_URL, href)})
    return publications


def parse_deakin_profile(html: str, url: str, existing: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    json_ld = parse_json_ld(soup)
    lines = text_lines(soup)

    profile_links = read_json(PROFILE_LINKS_PATH, {})
    default_name = profile_links.get("name", "Muhammad Ismail") if isinstance(profile_links, dict) else "Muhammad Ismail"
    default_title = (
        profile_links.get("title", "PhD Researcher in Information Technology, Deakin University, Australia")
        if isinstance(profile_links, dict)
        else "PhD Researcher in Information Technology, Deakin University, Australia"
    )

    title = clean_text(str(json_ld.get("jobTitle", ""))) or find_title(lines, default_title)
    affiliation = existing.get("affiliation") or "Deakin University, Australia"
    affiliation_value = json_ld.get("affiliation") or json_ld.get("worksFor")
    if isinstance(affiliation_value, dict):
        affiliation = clean_text(str(affiliation_value.get("name", ""))) or affiliation
    elif isinstance(affiliation_value, str):
        affiliation = clean_text(affiliation_value) or affiliation
    else:
        affiliation = find_affiliation(lines, affiliation)

    biography = (
        clean_text(str(json_ld.get("description", "")))
        or extract_section(lines, "BIO")
        or first_meta(soup, 'meta[name="description"]', 'meta[property="og:description"]')
        or existing.get("biography", "")
    )

    return {
        "source": "deakin_expert_profile",
        "source_url": url,
        "last_updated": date.today().isoformat(),
        "profile_link": url,
        "name": clean_text(str(json_ld.get("name", ""))) or default_name,
        "title": title,
        "affiliation": affiliation,
        "biography": biography,
        "research_summary": existing.get("research_summary") or DEFAULT_SUMMARY,
        "publications": extract_publications(soup) or existing.get("publications", []),
    }


def main() -> int:
    url = profile_url()
    existing = read_json(DEAKIN_PATH, {})
    if not isinstance(existing, dict):
        existing = {}
    try:
        html = fetch_deakin_html(url)
        parsed = parse_deakin_profile(html, url, existing)
        write_json(DEAKIN_PATH, parsed)
        print(f"Saved Deakin profile data to {DEAKIN_PATH}")
        return 0
    except Exception as exc:
        fallback = {
            "source": existing.get("source", "manual_fallback"),
            "source_url": url,
            "last_updated": existing.get("last_updated", date.today().isoformat()),
            "fetch_status": f"automatic fetch failed: {exc}",
            "profile_link": url,
            "name": existing.get("name", "Muhammad Ismail"),
            "title": existing.get(
                "title", "PhD Researcher in Information Technology, Deakin University, Australia"
            ),
            "affiliation": existing.get("affiliation", "Deakin University, Australia"),
            "biography": existing.get("biography", ""),
            "research_summary": existing.get("research_summary", DEFAULT_SUMMARY),
            "publications": existing.get("publications", []),
        }
        write_json(DEAKIN_PATH, fallback)
        print(f"Deakin automatic update skipped: {exc}")
        print("Existing Deakin data was preserved in data/deakin_profile.json")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
