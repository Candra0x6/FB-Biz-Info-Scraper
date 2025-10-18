# Product Requirements Document (PRD) — Facebook Business Info Scraper (Selenium)

**Project name:** FB-Biz-Info-Scraper
**Author:** (you)
**Date:** 2025-10-17
**Audience:** Product owner, developer(s), QA, legal/compliance

---

## 1. Summary / Purpose

Build a reliable, maintainable tool that automatically discovers **public Facebook Business Pages** by performing Google searches and extracts **publicly available** business information (name, description/about, website, phone, source URL) using **Selenium** (no Facebook API, no login). Export results to Excel for lead generation, local-market research, or enrichment workflows.

This PRD mirrors the structure and discipline of the WA-Website-Offer-Automation PRD (rate-limits, dry-run, logging, session handling) but focuses on discovery + scraping of *public* Facebook content discovered via Google.

---

## 2. Goals & Success Metrics

**Goals**

* Automate discovery of public Facebook Business Pages using configurable Google queries.
* Scrape consistent, structured business info from each page without logging in to Facebook.
* Produce clean, validated Excel (`.xlsx`) export ready for downstream use.
* Provide safe rate-limiting and retry behavior to reduce blocking risk.
* Offer dry-run and sampling modes for QA and small-scale verification.

**Success Metrics**

* ≥ 90% parsing accuracy for core fields (Business Name, Source URL).
* ≥ 80% extraction of at least one contact method (Website or Phone) when present on page.
* Per-query coverage: up to 50 unique Facebook pages (configurable).
* Excel export completes without corruption for runs up to 5,000 rows.
* No requirement to log in to Facebook (tool must never require credentials).

---

## 3. Non-functional Constraints & Legal / Safety

* **No Facebook login** — strictly public pages only.
* **No CAPTCHA bypassing** — if Google or Facebook produces CAPTCHA, the tool will detect and pause/stop; present instructions to operator.
* **Comply with robots/terms** — this is a best-effort, conservative scraper for small-scale lead-gen. Include legal/ethics notice in README.
* **No storage of PII beyond the export** unless operator explicitly enables enrichment (future).
* **Rate-limited** and randomized delays to reduce automated detection risk.

---

## 4. High-level Flow / Data Flow

### Input

* `queries.txt` (one Google search query per line) **or** a CSV/Excel list of search queries. Example query:

  ```
  site:facebook.com "restaurant" "Los Angeles" "Call Now"
  ```

* Config flags: `--max-per-query`, `--headless`, `--dry-run`, `--profile-path`, `--output-file`.

### Process Flow

1. Start Selenium WebDriver (Chrome/Edge). Optionally headless or headed per `--headless`.
2. For each query:

   * Open Google search page (`https://www.google.com/search?q=<query>`).
   * Scroll / paginate results up to configured depth; collect unique result links that contain `facebook.com`.
   * Apply domain/url filters to avoid non-business pages (e.g., profile vs page vs post).
   * Trim duplicates and limit to `--max-per-query` results.
3. For each Facebook page URL:

   * Visit page with Selenium.
   * Wait for DOM elements to load; scroll to trigger lazy load.
   * Extract:

     * **Business Name** — from page header/title/meta.
     * **Description** — About / page description / `<meta name="description">`.
     * **Website** — explicit website link or `About` link.
     * **Phone** — regex extraction from visible phone text.
     * **Source URL** — canonical URL visited.
     * **Other** (optional): address, category, hours if visible.
   * Validate and normalize fields (trim whitespace, normalize phone to E.164 when possible).
   * Record extraction status/errors.
4. Save structured results into `results.xlsx` (or CSV) including metadata (query used, scrape timestamp, HTML snapshot path optional).

### Output Format (Excel)

| Business Name | Description | Website | Phone | Source URL | Query | Timestamp | Parse Status |
| ------------- | ----------- | ------- | ----- | ---------- | ----- | --------- | ------------ |

---

## 5. Features (High-level)

1. **Query-driven discovery**: use Google search queries as the discovery mechanism.
2. **Selenium-based scraping**: no Facebook API; robust waiting and scrolling logic.
3. **Field extraction & normalization**: name, description, website, phone, source URL.
4. **Rate limiting & randomization**: variable delays per action (search scroll, page visit, extraction).
5. **Retry & skip logic**: configurable retry attempts for navigation and extraction; skip after N failures.
6. **Dry-run mode**: simulate discovery and print planned page visits and extracted placeholders without saving.
7. **Logging**: CSV/JSON log of successes, failures, and errors with timestamps.
8. **HTML snapshot (optional)**: save page HTML for manual inspection (configurable).
9. **CLI configuration**: flags for headless, profile, timeouts, max results, output path.
10. **Basic proxy support** (future/optional): allow SOCKS/HTTP proxy for scale.

---

## 6. Functional Requirements (Detailed)

### 6.1 Inputs & CLI

* `--queries FILE` (required) — newline text file or CSV with search queries.
* `--max-per-query INT` (default 50) — limit per query.
* `--headless` — run headless.
* `--profile-path PATH` — optional Chrome user-data dir for persisted state (if desired for cookie reuse on Google).
* `--output FILE` (default `results.xlsx`) — output path.
* `--dry-run` — do not visit Facebook pages, only collect search-result URLs.
* `--snapshot-html` — save page HTML to `snapshots/` for each page.

### 6.2 Discovery Rules

* Only include result URLs that contain `facebook.com` AND appear to be a Page (patterns: `/pages/`, `facebook.com/<page-name>`, not a `profile.php` personal profile or single post).
* Deduplicate by canonical URL (strip query params like `?ref=`).

### 6.3 Extraction Logic & Fallbacks

* Primary selectors:

  * Business Name: header (aria-label/title), `<meta property="og:title">`, `<title>`.
  * Description: `<meta name="description">`, About section (if visible).
  * Website: a link element or About section anchor with domain not facebook.com.
  * Phone: regex patterns for international numbers and common local formats.
* Fallbacks:

  * If About section is collapsed, attempt to click or scroll into view (but do not log in).
  * If meta tags missing, parse visible text blocks for contact patterns.
* Validation:

  * Phone regex normalization; accept numbers with `+` and E.164-like formats.
  * Website sanitation: add `http://` if protocol missing and validate domain-like structure.

### 6.4 Rate-Limiting & Anti-blocking

* Per-action randomized delays (configurable):

  * Between Google page scrolls: 1–3s.
  * Between collecting links: 0.5–2s.
  * Between page visits: 2–6s (default); configurable larger windows available.
* Long rest after batches: after N pages (configurable 10–20), rest 60–300s.
* Respect Google throttling: detect CAPTCHA/consent screens. If encountered, pause and print operator action instructions.
* Respect maximal daily operation guidance in README; do not recommend large-scale scraping without proxies and legal review.

### 6.5 Error Handling & Retries

* Navigation errors: retry up to 3 times with backoff (2x).
* Parsing errors: log specific missing fields; attempt lightweight alternate extraction once.
* Unreachable/blocked pages: mark as `blocked` and continue.

### 6.6 Logging & Monitoring

* Structured log file (CSV/JSON) with columns:

  ```
  timestamp, query, source_url, business_name, website, phone, description, status, error, snapshot_path
  ```
* Console progress summary: processed / pending / successes / failures.
* Optionally produce small report at end (counts per query, top error types).

### 6.7 Dry-Run Mode

* Collect candidate Facebook URLs and show sample parsed fields using only meta tags and URL heuristics — do not navigate into Facebook pages.
* Good for operator to confirm queries and capture potential over/under-broad queries.

---

## 7. Technical Requirements & Stack

| Component      | Description                                                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Language       | Python 3.10+                                                                                                                    |
| Core libraries | `selenium`, `pandas`, `openpyxl`, `requests` (for URL validation), `tqdm`, `python-logging`, `re`, `time`, `random`, `argparse` |
| Browser Driver | ChromeDriver or EdgeDriver (matching installed browser)                                                                         |
| Output File    | `results.xlsx` (primary) + optional `results.csv`, `snapshots/`                                                                 |
| Config         | YAML or JSON config file for defaults (delays, retries, selectors)                                                              |

---

## 8. Implementation Notes (Code Highlights)

**Starting Selenium (headless optional)**

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import os

options = Options()
if headless:
    options.add_argument("--headless=new")
if profile_path:
    os.makedirs(profile_path, exist_ok=True)
    options.add_argument(f"--user-data-dir={profile_path}")

# reduce detection surface
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(options=options)
```

**Sample phone regex and normalization**

```python
PHONE_REGEXES = [
    r"\+\d{1,3}\s?\d{1,14}",
    r"\(\d{3}\)\s?\d{3}[-\s]\d{4}",
    r"\d{3}[-\s]\d{3}[-\s]\d{4}"
]
```

**Example Google search URL**

```
https://www.google.com/search?q={urlencoded_query}&num=10
```

**Excel export**

Use `pandas.DataFrame` + `DataFrame.to_excel(output_file, index=False)` with `openpyxl`.

---

## 9. UX / Operator Flow

1. Prepare `queries.txt` with one Google query per line.
2. Configure `config.yml` (optional) to set delays, retries, max-per-query.
3. Run the script:

   * Dry-run: `python fb_scraper.py --queries queries.txt --dry-run`
   * Live run: `python fb_scraper.py --queries queries.txt --output results.xlsx`
4. (If enabled) inspect `snapshots/` for saved HTML of pages with parsing issues.
5. Review `results.xlsx` and `log.csv`. Re-run problematic queries with adjusted settings.

---

## 10. Testing Plan

* **Unit tests** for:

  * URL filtering logic (detect Page vs Profile vs Post).
  * Phone regex normalization.
  * Meta tag parsing functions.
* **Integration tests**:

  * Run small sets of 5 queries (5 pages each) in headed mode to verify selectors; compare output to manual ground truth.
  * Dry-run mode verification (no Facebook visits).
* **Acceptance tests**:

  * Run with `--max-per-query 10` on a set of 10 queries; confirm Excel exported; ≥90% names extracted.
* **Edge-case tests**:

  * Google CAPTCHA detection: simulate and verify graceful stop.
  * Pages with JavaScript-only content: verify our scroll/wait attempts and snapshot saved.

---

## 11. Risks & Mitigations

| Risk                                 | Mitigation                                                                                                                                       |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Google CAPTCHA or blocking           | Randomized delays, smaller per-run volume, optional use of operator-driven proxy/rotation in future. Detect CAPTCHA and pause with instructions. |
| Facebook dynamic layout changes      | Use robust multi-selector approach (meta tags + visible text). Make selectors configurable via `config.yml`.                                     |
| Partial / inconsistent data on pages | Record parse-status and implement HTML snapshot for manual inspection.                                                                           |
| Legal / Terms-of-Service concerns    | Do not log in or access non-public data. Add legal notice; limit scale unless legal review completed.                                            |
| IP-based rate-limiting when scaling  | Add proxy rotation (future) and per-run conservative caps.                                                                                       |

---

## 12. Future Enhancements

* **Proxy rotation & concurrency** for large-scale runs (with legal review).
* **Advanced enrichment**: combine results with Google Maps / Yelp APIs (opt-in).
* **GUI** for non-technical operators with job scheduling.
* **Automatic dedupe & enrichment** (company name normalization, mapping to GMB).
* **Webhook / Database export** (push results to CRM).

---

## 13. Acceptance Criteria (for release to QA)

* Script runs in both `--dry-run` and live modes without crashing for sample dataset (10 queries).
* `results.xlsx` contains columns: Business Name, Description, Website, Phone, Source URL, Query, Timestamp, Parse Status.
* Logging file (`log.csv`) present with per-row statuses.
* Tool detects Google CAPTCHA and stops gracefully with operator message.
* Documentation (README) explains legal constraints, configuration, and operator steps.

---

## 14. Deliverables

* `fb_scraper.py` (main script) + modular helpers (`discovery.py`, `extractors.py`, `utils.py`)
* `config.yml` with configurable delays/selectors/retries
* `requirements.txt` and `README.md` (install + run instructions + legal/ethics notice)
* Unit tests (pytest) for the core parsing helpers
* Example `queries.txt` and sample `results.xlsx` from a 5-query test run (for QA)

---