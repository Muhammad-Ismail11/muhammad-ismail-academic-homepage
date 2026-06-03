# Muhammad Ismail Academic Homepage

Static academic homepage for **Muhammad Ismail**, PhD Researcher in Information Technology at **Deakin University, Australia**.

The site is generated from JSON data files and is optimized for name disambiguation SEO around Google Scholar, Deakin Expert Profile, LinkedIn, GitHub, UAV-assisted V2X communication, vehicular networks, resource allocation, trajectory optimization, electric vehicles smart grid, V2G, ADMM, privacy-preserving optimization, and cybersecurity smart grids.

## Profile Links

- Google Scholar: https://scholar.google.com/citations?user=zbOWRgkAAAAJ&hl=en
- Deakin University Expert Profile: https://experts.deakin.edu.au/69200-muhammad-ismail
- LinkedIn: https://linkedin.com/in/muhammad-ismail-researcher-mi?originalSubdomain=pk
- GitHub: https://github.com/Muhammad-Ismail11
- ORCID: add later in `data/profile_links.json`
- ResearchGate: add later in `data/profile_links.json`

## Project Structure

```text
academic-homepage/
|-- index.html
|-- style.css
|-- script.js
|-- README.md
|-- requirements.txt
|-- sitemap.xml
|-- robots.txt
|-- .gitignore
|-- data/
|   |-- profile_links.json
|   |-- publications.json
|   `-- deakin_profile.json
|-- scripts/
|   |-- update_scholar.py
|   |-- update_deakin.py
|   |-- build_site.py
|   `-- update_all.py
|-- assets/
|   `-- profile.jpg
`-- venv/
```

## Setup

Create and activate the local virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

No packages are required globally. VS Code is configured to use `venv\Scripts\python.exe`.

## Update Publications and Rebuild

Run:

```powershell
.\venv\Scripts\python.exe scripts\update_all.py
```

This runs:

```text
scripts/update_scholar.py
scripts/update_deakin.py
scripts/build_site.py
```

When a new paper appears on the Google Scholar profile, `update_scholar.py` compares fetched publications with `data/publications.json` by normalized title. It updates automatic fields such as authors, venue, year, citations, and Scholar link, while preserving manually edited fields:

- `enhanced_display_title`
- `doi`
- `quartile`
- `citescore`
- `impact_factor`
- `core_rank`
- `author_role`
- `contribution_note`

## Manual Ranking Fields

Google Scholar does not directly provide Q1/Q2/Q3/Q4 quartile, CiteScore, Impact Factor, CORE ranking, or author contribution data.

Edit these fields manually in:

```text
data/publications.json
```

Then rebuild:

```powershell
.\venv\Scripts\python.exe scripts\build_site.py
```

Do not edit the `title` field unless the Google Scholar title itself is wrong. Use `enhanced_display_title` for website-only display/SEO wording.

## If Google Scholar Blocks Scraping

The updater uses one delayed request to the public profile publication list and does not aggressively scrape. Google Scholar may still show a CAPTCHA or block automated access.

If that happens:

1. Open `data/publications.json`.
2. Add or update publication records manually.
3. Keep the same JSON fields.
4. Run `.\venv\Scripts\python.exe scripts\build_site.py`.

You can also merge a manually exported JSON file:

```powershell
.\venv\Scripts\python.exe scripts\update_scholar.py --manual-json path\to\manual_publications.json
```

## Local Preview

Open `index.html` directly in a browser, or run:

```powershell
.\venv\Scripts\python.exe -m http.server 8000
```

Then open:

```text
http://localhost:8000
```

## GitHub Pages Deployment

Expected repository:

```text
https://github.com/Muhammad-Ismail11/muhammad-ismail-academic-homepage
```

Expected live URL:

```text
https://muhammad-ismail11.github.io/muhammad-ismail-academic-homepage/
```

Deploy from the repository root:

```powershell
git init
git branch -M main
git add .
git commit -m "Build academic homepage"
git remote add origin https://github.com/Muhammad-Ismail11/muhammad-ismail-academic-homepage.git
git push -u origin main
```

In GitHub:

```text
Settings -> Pages -> Build and deployment
Source: Deploy from a branch
Branch: main
Folder: /root
Save
```

If the repository name or owner changes, update `SITE_URL` before building:

```powershell
$env:SITE_URL="https://your-user.github.io/your-repo/"
.\venv\Scripts\python.exe scripts\build_site.py
```

## Add Homepage URL to Google Scholar

After GitHub Pages is live:

1. Open your Google Scholar profile.
2. Select profile edit/settings.
3. Add this homepage URL:

```text
https://muhammad-ismail11.github.io/muhammad-ismail-academic-homepage/
```

Also add the same URL to LinkedIn, GitHub profile, ORCID, ResearchGate, and Deakin profile if editable.

## SEO Notes

The generated homepage includes:

- Meta title, description, keywords, author, canonical URL
- Open Graph tags
- Twitter card tags
- JSON-LD `Person`
- JSON-LD `ScholarlyArticle` records
- `sitemap.xml`
- `robots.txt`

Submit the deployed site and sitemap to Google Search Console after deployment.
