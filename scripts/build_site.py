"""Build the static academic homepage from JSON data files."""

from __future__ import annotations

import html
import json
import os
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PROFILE_LINKS_PATH = DATA_DIR / "profile_links.json"
PUBLICATIONS_PATH = DATA_DIR / "publications.json"
DEAKIN_PATH = DATA_DIR / "deakin_profile.json"

SITE_URL = os.environ.get(
    "SITE_URL", "https://muhammad-ismail11.github.io/muhammad-ismail-academic-homepage/"
).rstrip("/") + "/"

RESEARCH_SUMMARY = (
    "My research focuses on intelligent, secure, and optimized connected systems, including "
    "UAV-assisted vehicular communication and distributed electric vehicle coordination for smart grids."
)

RESEARCH_AREAS = [
    "UAV-assisted V2X Communication",
    "Vehicular Networks",
    "Resource Allocation",
    "Trajectory Optimization",
    "Smart Grid Cybersecurity",
    "Electric Vehicle Charging/Discharging",
    "V2G",
    "Distributed Optimization",
    "ADMM",
    "Privacy-Preserving Coordination",
]

SEO_KEYWORDS = [
    "Muhammad Ismail Deakin University",
    "Muhammad Ismail Google Scholar",
    "Muhammad Ismail Deakin Expert Profile",
    "Muhammad Ismail LinkedIn",
    "Muhammad Ismail GitHub",
    "Muhammad Ismail UAV-assisted V2X",
    "Muhammad Ismail vehicular networks",
    "Muhammad Ismail resource allocation",
    "Muhammad Ismail trajectory optimization",
    "Muhammad Ismail electric vehicles smart grid",
    "Muhammad Ismail V2G",
    "Muhammad Ismail ADMM",
    "Muhammad Ismail privacy-preserving optimization",
    "Muhammad Ismail cybersecurity smart grids",
]


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def publication_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        pubs = payload.get("publications", [])
        if isinstance(pubs, list):
            return [item for item in pubs if isinstance(item, dict)]
    return []


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def text(value: Any, fallback: str = "") -> str:
    return str(fallback if value is None or value == "" else value)


def human_date(value: date) -> str:
    return value.strftime("%B %d, %Y").replace(" 0", " ")


def int_value(value: Any) -> int:
    try:
        return int(str(value).strip() or "0")
    except ValueError:
        return 0


def float_sort_value(value: Any) -> str:
    try:
        return str(float(str(value).strip()))
    except ValueError:
        return ""


def doi_or_link(pub: dict[str, Any]) -> tuple[str, str]:
    doi = text(pub.get("doi")).strip()
    link = text(pub.get("link")).strip()
    if doi:
        if doi.startswith(("http://", "https://")):
            return doi, doi
        if doi.startswith("10."):
            return f"https://doi.org/{quote(doi, safe='/')}", doi
        return doi, doi
    if link:
        return link, "Publication link"
    return "", "Add DOI/link"


def sort_publications(publications: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        publications,
        key=lambda pub: (int_value(pub.get("year")), int_value(pub.get("citations")), text(pub.get("title")).lower()),
        reverse=True,
    )


def h_index(publications: list[dict[str, Any]]) -> int:
    citations = sorted((int_value(pub.get("citations")) for pub in publications), reverse=True)
    h = 0
    for index, count in enumerate(citations, start=1):
        if count >= index:
            h = index
    return h


def profile_cards(profile: dict[str, Any]) -> str:
    cards = [
        ("Google Scholar", "Citations and publications", profile.get("google_scholar"), "GS"),
        ("Deakin Expert Profile", "University researcher profile", profile.get("deakin"), "DU"),
        ("LinkedIn", "Academic and professional network", profile.get("linkedin"), "in"),
        ("GitHub", "Code and research projects", profile.get("github"), "GH"),
        ("ORCID", "Persistent researcher identifier", profile.get("orcid"), "ID"),
        ("ResearchGate", "Research networking profile", profile.get("researchgate"), "RG"),
    ]
    rendered: list[str] = []
    for label, description, url, initials in cards:
        if url:
            rendered.append(
                f'''<a class="profile-link-card" href="{esc(url)}" target="_blank" rel="noopener noreferrer" aria-label="{esc(label)}">
          <span class="profile-icon">{esc(initials)}</span>
          <span><strong>{esc(label)}</strong><small>{esc(description)}</small></span>
        </a>'''
            )
        else:
            rendered.append(
                f'''<div class="profile-link-card placeholder-card" aria-label="{esc(label)} placeholder">
          <span class="profile-icon muted">{esc(initials)}</span>
          <span><strong>{esc(label)}</strong><small>Add profile URL in data/profile_links.json</small></span>
        </div>'''
            )
    return "\n        ".join(rendered)


def publication_rows(publications: list[dict[str, Any]]) -> str:
    rows: list[str] = []
    for pub in publications:
        url, label = doi_or_link(pub)
        title = text(pub.get("title"))
        title_html = (
            f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(title)}</a>' if url else esc(title)
        )
        doi_html = (
            f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'
            if url
            else '<span class="placeholder">Add DOI/link</span>'
        )
        rows.append(
            f'''<tr>
              <td data-col="title" data-value="{esc(title.lower())}">{title_html}</td>
              <td data-col="enhanced" data-value="{esc(text(pub.get("enhanced_display_title"), title).lower())}">{esc(text(pub.get("enhanced_display_title"), title))}</td>
              <td data-col="authors" data-value="{esc(text(pub.get("authors")).lower())}">{esc(pub.get("authors"))}</td>
              <td data-col="venue" data-value="{esc(text(pub.get("venue")).lower())}">{esc(pub.get("venue"))}</td>
              <td data-col="year" data-value="{esc(text(pub.get("year")))}">{esc(text(pub.get("year"), "Add year"))}</td>
              <td data-col="citations" data-value="{int_value(pub.get("citations"))}">{int_value(pub.get("citations"))}</td>
              <td data-col="doi" data-value="{esc(label.lower())}">{doi_html}</td>
              <td data-col="quartile" data-value="{esc(text(pub.get("quartile")).lower())}">{esc(text(pub.get("quartile"), "Add quartile"))}</td>
              <td data-col="citescore" data-value="{esc(float_sort_value(pub.get("citescore")))}">{esc(text(pub.get("citescore"), "Add CiteScore"))}</td>
              <td data-col="impact" data-value="{esc(float_sort_value(pub.get("impact_factor")))}">{esc(text(pub.get("impact_factor"), "Add impact factor"))}</td>
              <td data-col="core" data-value="{esc(text(pub.get("core_rank")).lower())}">{esc(text(pub.get("core_rank"), "Add CORE rank"))}</td>
              <td data-col="role" data-value="{esc((text(pub.get("author_role")) + " " + text(pub.get("contribution_note"))).lower())}"><strong>{esc(pub.get("author_role"))}</strong><br>{esc(pub.get("contribution_note"))}</td>
            </tr>'''
        )
    return "\n            ".join(rows)


def compact_json_ld(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, val in value.items():
            if val is None or val == "" or val == []:
                continue
            cleaned[key] = compact_json_ld(val)
        return cleaned
    if isinstance(value, list):
        return [compact_json_ld(item) for item in value if item is not None and item != "" and item != []]
    return value


def build_json_ld(profile: dict[str, Any], deakin: dict[str, Any], publications: list[dict[str, Any]]) -> str:
    same_as = [
        profile.get("google_scholar"),
        profile.get("deakin"),
        profile.get("linkedin"),
        profile.get("github"),
        profile.get("orcid"),
        profile.get("researchgate"),
    ]
    graph: list[dict[str, Any]] = [
        {
            "@type": "Person",
            "@id": f"{SITE_URL}#person",
            "name": profile.get("name", "Muhammad Ismail"),
            "givenName": "Muhammad",
            "familyName": "Ismail",
            "jobTitle": "PhD Researcher in Information Technology",
            "description": RESEARCH_SUMMARY,
            "affiliation": {
                "@type": "CollegeOrUniversity",
                "name": "Deakin University",
                "url": "https://www.deakin.edu.au/",
            },
            "url": SITE_URL,
            "image": f"{SITE_URL}assets/profile.jpg",
            "sameAs": [url for url in same_as if url],
            "knowsAbout": RESEARCH_AREAS + [
                "5G/6G vehicular communication",
                "Smart grids",
                "Cybersecurity for smart grids",
                "Distributed networking",
            ],
        },
        {
            "@type": "ProfilePage",
            "@id": f"{SITE_URL}#profile-page",
            "url": SITE_URL,
            "mainEntity": {"@id": f"{SITE_URL}#person"},
            "dateModified": date.today().isoformat(),
        },
    ]

    for position, pub in enumerate(publications, start=1):
        url, _ = doi_or_link(pub)
        graph.append(
            {
                "@type": "ScholarlyArticle",
                "@id": f"{SITE_URL}#publication-{position}",
                "position": position,
                "headline": pub.get("title"),
                "name": pub.get("enhanced_display_title") or pub.get("title"),
                "author": pub.get("authors"),
                "datePublished": pub.get("year"),
                "isPartOf": pub.get("venue"),
                "url": url or SITE_URL,
                "sameAs": pub.get("link") or url,
                "citationCount": int_value(pub.get("citations")),
                "mainEntityOfPage": SITE_URL,
            }
        )

    payload = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(compact_json_ld(payload), indent=2, ensure_ascii=False)


def build_index(profile: dict[str, Any], publications_payload: Any, deakin: dict[str, Any]) -> str:
    publications = sort_publications(publication_list(publications_payload))
    updated = human_date(date.today())
    metrics_citations = sum(int_value(pub.get("citations")) for pub in publications)
    metrics_h_index = h_index(publications)
    metrics_i10 = sum(1 for pub in publications if int_value(pub.get("citations")) >= 10)
    year_values = [int_value(pub.get("year")) for pub in publications if int_value(pub.get("year"))]
    year_range = f"{min(year_values)}-{max(year_values)}" if year_values else "Add years"
    json_ld = build_json_ld(profile, deakin, publications)

    meta_title = "Muhammad Ismail | Deakin University | Google Scholar | UAV-assisted V2X and Smart Grids"
    meta_description = (
        "Academic homepage of Muhammad Ismail, PhD Researcher in Information Technology at Deakin University, "
        "Australia. Research in UAV-assisted V2X communication, vehicular networks, resource allocation, "
        "trajectory optimization, electric vehicles smart grid, V2G, ADMM, privacy-preserving optimization, "
        "and cybersecurity smart grids."
    )
    keywords = ", ".join(SEO_KEYWORDS)
    areas_html = "\n          ".join(f"<li>{esc(area)}</li>" for area in RESEARCH_AREAS)

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(meta_title)}</title>
  <meta name="description" content="{esc(meta_description)}">
  <meta name="keywords" content="{esc(keywords)}">
  <meta name="author" content="{esc(profile.get("name", "Muhammad Ismail"))}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(SITE_URL)}">

  <meta property="og:type" content="profile">
  <meta property="og:title" content="{esc(meta_title)}">
  <meta property="og:description" content="{esc(meta_description)}">
  <meta property="og:url" content="{esc(SITE_URL)}">
  <meta property="og:image" content="{esc(SITE_URL)}assets/profile.jpg">
  <meta property="profile:first_name" content="Muhammad">
  <meta property="profile:last_name" content="Ismail">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(meta_title)}">
  <meta name="twitter:description" content="{esc(meta_description)}">
  <meta name="twitter:image" content="{esc(SITE_URL)}assets/profile.jpg">

  <link rel="stylesheet" href="style.css">
  <script type="application/ld+json">
{json_ld}
  </script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="site-header">
    <nav class="nav" aria-label="Primary navigation">
      <a class="brand" href="#top">{esc(profile.get("name", "Muhammad Ismail"))}</a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="nav-menu">Menu</button>
      <div id="nav-menu" class="nav-links">
        <a href="#research">Research</a>
        <a href="#profiles">Profiles</a>
        <a href="#publications">Publications</a>
        <a href="#contact">Contact</a>
      </div>
    </nav>
  </header>

  <main id="main">
    <section id="top" class="hero section">
      <div class="hero-content">
        <div class="hero-copy">
          <p class="eyebrow">Muhammad Ismail Deakin University</p>
          <h1>{esc(profile.get("name", "Muhammad Ismail"))}</h1>
          <p class="subtitle">PhD Researcher in Information Technology</p>
          <p class="affiliation">Deakin University, Australia</p>
          <p class="summary">{esc(RESEARCH_SUMMARY)}</p>
          <div class="hero-actions">
            <a class="button primary" href="{esc(profile.get("google_scholar"))}" target="_blank" rel="noopener noreferrer">Google Scholar</a>
            <a class="button secondary" href="{esc(profile.get("deakin"))}" target="_blank" rel="noopener noreferrer">Deakin Expert Profile</a>
            <a class="button secondary" href="#publications">Publications</a>
          </div>
        </div>
        <aside class="profile-panel" aria-label="Academic profile summary">
          <div class="portrait-wrap">
            <img class="portrait" src="assets/profile.jpg" alt="Portrait of Muhammad Ismail">
            <div class="portrait-fallback" aria-hidden="true">MI</div>
          </div>
          <dl>
            <div><dt>Affiliation</dt><dd>{esc(deakin.get("affiliation", "Deakin University, Australia"))}</dd></div>
            <div><dt>Research Identity</dt><dd>Intelligent, secure, and optimized connected systems</dd></div>
            <div><dt>Publication Years</dt><dd>{esc(year_range)}</dd></div>
            <div><dt>Last Updated</dt><dd>{esc(updated)}</dd></div>
          </dl>
        </aside>
      </div>
    </section>

    <section id="research" class="section">
      <div class="section-heading">
        <p class="eyebrow">Research Summary</p>
        <h2>Connected Systems, Vehicular Networks, and Smart Grids</h2>
      </div>
      <p class="lead">{esc(RESEARCH_SUMMARY)}</p>
      <ul class="research-list">
          {areas_html}
      </ul>
    </section>

    <section class="section metrics" aria-label="Publication metrics">
      <div class="metric"><strong>{len(publications)}</strong><span>Publications tracked</span></div>
      <div class="metric"><strong>{metrics_citations}</strong><span>Scholar citations in data file</span></div>
      <div class="metric"><strong>{metrics_h_index}</strong><span>Computed h-index from table</span></div>
      <div class="metric"><strong>{metrics_i10}</strong><span>Computed i10-index from table</span></div>
    </section>

    <section id="profiles" class="section">
      <div class="section-heading">
        <p class="eyebrow">Academic Profiles</p>
        <h2>Verified Research Links</h2>
      </div>
      <div class="profile-links">
        {profile_cards(profile)}
      </div>
    </section>

    <section id="publications" class="section">
      <div class="section-heading">
        <p class="eyebrow">Publications</p>
        <h2>Searchable and Sortable Publication Table</h2>
        <p class="source-note">Quartile, CiteScore, Impact Factor, and CORE ranking are manually editable fields and are not directly provided by Google Scholar.</p>
      </div>
      <div class="table-tools">
        <label for="publication-search">Search publications</label>
        <input id="publication-search" type="search" placeholder="Search title, venue, year, V2X, smart grid, ADMM">
      </div>
      <div class="table-wrap" role="region" aria-label="Publications table" tabindex="0">
        <table class="publication-table">
          <thead>
            <tr>
              <th scope="col"><button type="button" data-sort-key="title">Paper title</button></th>
              <th scope="col"><button type="button" data-sort-key="enhanced">Enhanced display title</button></th>
              <th scope="col"><button type="button" data-sort-key="authors">Authors</button></th>
              <th scope="col"><button type="button" data-sort-key="venue">Venue</button></th>
              <th scope="col"><button type="button" data-sort-key="year" data-sort-type="number">Year</button></th>
              <th scope="col"><button type="button" data-sort-key="citations" data-sort-type="number">Citations</button></th>
              <th scope="col"><button type="button" data-sort-key="doi">DOI/link</button></th>
              <th scope="col"><button type="button" data-sort-key="quartile">Quartile</button></th>
              <th scope="col"><button type="button" data-sort-key="citescore" data-sort-type="number">CiteScore</button></th>
              <th scope="col"><button type="button" data-sort-key="impact" data-sort-type="number">Impact factor</button></th>
              <th scope="col"><button type="button" data-sort-key="core">CORE rank</button></th>
              <th scope="col"><button type="button" data-sort-key="role">Author role/contribution</button></th>
            </tr>
          </thead>
          <tbody>
            {publication_rows(publications)}
          </tbody>
        </table>
      </div>
    </section>

    <section id="contact" class="section contact">
      <div class="section-heading">
        <p class="eyebrow">Contact</p>
        <h2>Muhammad Ismail Google Scholar, Deakin Expert Profile, LinkedIn, and GitHub</h2>
      </div>
      <p>Research keywords: {esc(", ".join(SEO_KEYWORDS))}.</p>
      <p>Last updated: <time datetime="{date.today().isoformat()}">{esc(updated)}</time></p>
    </section>
  </main>

  <footer class="footer">
    <p>&copy; <span id="year">{date.today().year}</span> Muhammad Ismail. Academic homepage for research visibility and publication metadata.</p>
  </footer>

  <script src="script.js"></script>
</body>
</html>
'''


def build_sitemap() -> str:
    today = date.today().isoformat()
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
'''


def build_robots() -> str:
    return f'''User-agent: *
Allow: /

Sitemap: {SITE_URL}sitemap.xml
'''


def main() -> int:
    profile = read_json(PROFILE_LINKS_PATH, {})
    publications = read_json(PUBLICATIONS_PATH, {"publications": []})
    deakin = read_json(DEAKIN_PATH, {})
    if not isinstance(profile, dict):
        raise RuntimeError("data/profile_links.json must contain a JSON object.")
    if not isinstance(deakin, dict):
        deakin = {}

    (PROJECT_ROOT / "index.html").write_text(build_index(profile, publications, deakin), encoding="utf-8")
    (PROJECT_ROOT / "sitemap.xml").write_text(build_sitemap(), encoding="utf-8")
    (PROJECT_ROOT / "robots.txt").write_text(build_robots(), encoding="utf-8")
    print("Built index.html, sitemap.xml, and robots.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
