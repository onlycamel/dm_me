# Vantage Node: High-Fidelity Corporate Intelligence Harvester

**Version:** 4.3 (Nexus Protocol)  
**Status:** Active / Stable

## Overview

Vantage Node is an advanced OSINT (Open Source Intelligence) extraction framework designed to autonomously identify, verify, and harvest contact intelligence from corporate entities. Unlike standard scrapers, it uses a "Bouncer" protocol to verify target relevance and a "Confidence Engine" to score the reliability of gathered data.

It is built for **High-Fidelity Yield**, prioritizing accuracy over volume. It rejects false positives (directories, irrelevant search results, spam traps) and aggressively hunts for deep signals via API leakage and archival reconstruction.

## Architecture

The system operates via a multi-vector extraction pipeline:

1.  **Target Resolver ("The Bouncer"):**
    * Validates input URLs.
    * If no URL exists, performs SERP reconnaissance (DuckDuckGo).
    * **Relevance Check:** Fetches the potential site and fuzzy-matches the page title against the business name to prevent "entity drift."

2.  **Deep Harvester (Vector A):**
    * **Direct Site Scan:** Uses `DrissionPage` (headless Chromium) to render JavaScript-heavy sites.
    * **Heuristic Navigation:** Intelligently clicks "Contact", "About", and "Team" pages.

3.  **CMS Hunter (Vector B):**
    * **WordPress API Enum:** Interrogates `/wp-json/wp/v2/users` to find hidden author slugs.
    * **Sitemap Scan:** Parses XML sitemaps for hardcoded email addresses.

4.  **The Archivist (Vector C):**
    * **Temporal Scan:** Queries the Wayback Machine (2015-2024) for historical contact data that has since been removed.
    * **Recency Sorting:** Prioritizes snapshots from 2023-2024.

5.  **Digital Footprint (Vector D):**
    * **Directory Sniper:** Scans Yelp, BBB, and YellowPages search snippets *without* visiting the sites (bypassing anti-bot protections) to extract emails from meta descriptions.

6.  **The Judge (Confidence Engine):**
    * Aggregates all findings.
    * Scores emails (0-100) based on source trust (Site > Footprint), domain matching, and syntax.
    * Filters out known junk (Wix sentry keys, placeholder emails, directory admin emails).

## Installation

1.  **Clone the Repository:**
    ```bash
    git clone [https://github.com/YOUR_USERNAME/vantage-node.git](https://github.com/YOUR_USERNAME/vantage-node.git)
    cd vantage-node
    ```

2.  **Set up Virtual Environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies:**
    ```bash
    pip install pandas drissionpage curl_cffi duckduckgo-search httpx
    ```

## Usage

1.  **Prepare Input:**
    Place a CSV file in the `input/` directory. The CSV must have at least a `BusinessName` column. `WebsiteURL` is optional (the system will find it if missing).

2.  **Configure:**
    Open `main.py` and set `INPUT_FILE` to your target CSV.

3.  **Engage:**
    ```bash
    python main.py
    ```

4.  **Output:**
    Results are saved to `output/[filename]_emails.csv`.
    * `Email`: The highest-confidence contact found.
    * `Sources`: Audit trail of where the email was found and its confidence score.

## Disclaimer

This tool is for educational purposes and authorized corporate intelligence gathering only. Ensure you comply with local regulations (GDPR/CCPA) and website Terms of Service when using automated scrapers.