# ffp_scraper_demo

A focused scraper project to extract the FFP (Federatie Financieel Planners) "Vermogensopbouw" contacts from the FFP "Vind een planner" directory.

This repository contains the code and deliverables for extracting the 169 contacts that match the "Vermogensopbouw" specialization. The scraper attempts a lightweight requests + BeautifulSoup approach and falls back to Playwright when browser-driven interaction is required (for the filter/pagination).

Repository contents
- `scrape_ffp.py` — main scraper (requests + BeautifulSoup with Playwright fallback). Produces CSV and XLSX output.
- `scraper.py` — small example scraper scaffold (lightweight scraper template).
- `requirements.txt` — Python dependencies (requests, beautifulsoup4, lxml, playwright, pandas, openpyxl).
- `ffp_vermogensopbouw_contacts.csv` — CSV output (169 contacts).
- `ffp_vermogensopbouw_contacts.xlsx` — Excel output.
- `debug_dom.py` — helper used during development to inspect DOM structure. Safe to remove if not needed.

Quick start (Windows PowerShell)

```powershell
# from the project folder
python -m venv .venv
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# If the Playwright fallback is used, install browser binaries:
& .\.venv\Scripts\python.exe -m playwright install chromium

# Run the scraper (collect up to 169 Vermogensopbouw contacts):
& .\.venv\Scripts\python.exe scrape_ffp.py --output ffp_vermogensopbouw_contacts.csv --max 169

# Outputs:
# - ffp_vermogensopbouw_contacts.csv
# - ffp_vermogensopbouw_contacts.xlsx
```

What the scraper collects
- `name` — planner name/title as on the profile page
- `email` — public email when present (may be empty)
- `phone` — phone number when present
- `website` — external website URL when present
- `address` — raw address block (heuristically extracted)
- `source_url` — profile page URL on `ffp.nl`

Data quality & legal notes
- The site explicitly states: "Commercieel gebruik van deze gegevens is niet toegestaan." You confirmed non-commercial use. Use the data responsibly and respect the site's terms.
- Addresses are extracted by heuristics (postal-code detection) and may need cleaning. I can add normalization (street/postcode/city) if you want.
- Some profiles omit email addresses; those rows will have an empty `email` column.

How the scraper works
- First tries request-based pagination and HTML parsing.
- If the filtered listing or pagination requires JavaScript to apply the 'Vermogensopbouw' checkbox, the script uses Playwright (headless Chromium) to load and paginate the listing, then visits each profile.
- Default politeness: 1s delay between profile page requests and retries on failure.

Deliverables
- `ffp_vermogensopbouw_contacts.csv` — the requested CSV with 169 contacts.
- `ffp_vermogensopbouw_contacts.xlsx` — Excel version of the CSV.

Reproducibility & troubleshooting
- Make sure the virtual environment is activated before running.
- If you receive import errors, re-run `pip install -r requirements.txt` within the venv.
- Playwright requires downloaded browsers; run `& .\\.venv\\Scripts\\python.exe -m playwright install chromium` if the script tries to use Playwright.

Pushing to GitHub
I will now attempt to commit these changes and push the repository to `https://github.com/apoorvpandey048/ffp_scraper_demo.git`.

Notes about pushing
- The remote repository must already exist on GitHub, or the push will fail. Creating a remote repo requires access to your GitHub account.
- Pushing may prompt for authentication. Ensure you have a working SSH key or HTTPS credentials (GitHub PAT) configured on your machine.

Contact / next steps
- Want me to clean addresses and normalize phones? Reply "clean".
- Want me to remove debug files and tidy the repo before pushing? Reply "tidy".
- If push fails, I will show the error and next steps (create remote repo or provide PAT/SSH setup).

---
Generated on: 2025-10-28
