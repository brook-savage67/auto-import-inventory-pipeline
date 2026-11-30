# Automated Automotive Inventory & Social Distribution Pipeline

An end-to-end Python ETL and automated publishing pipeline built to extract, normalize, and distribute right-hand-drive (RHD) vehicle inventory from major Japanese export portals into localized import platforms.

## Architecture & Key Features

* **Multi-Source Web Scrapers (`auto_goonet_spider.py`, `auto_sbi_spider.py`):**
  * **Domain-Driven Filtering:** Enforces strict registration-year constraints (e.g., 8-year import age compliance) and valid price boundaries prior to ingestion.
  * **Schema Normalization:** Maps heterogeneous Japanese dealer tables into a unified CSV schema with automated fallbacks (`"Blank"` handling, displacement typo sanitization, and multi-tier title extraction).
  * **Anti-Blocking & Rate-Limiting:** Uses randomized model shuffling, per-model inspection caps, and jittered request intervals to maintain low network footprints.
  * **Zero-Storage Asset Mapping:** Extracts remote CDN image galleries for direct hotlinking without local media storage overhead.
* **Automated Social Distribution (`auto_facebook_poster.py`):**
  * Integrates with the **Meta Graph API** to publish multi-photo vehicle carousels using unpublished media batching.
  * Uses dynamic template variation and paced scheduling to comply with platform anti-spam policies.

## Tech Stack
* **Language:** Python 3.11
* **Libraries:** `requests`, `BeautifulSoup4`, `csv`, `re`
* **APIs:** Meta Graph API (`v19.0`)

## Setup & Usage

1. Install dependencies:
   ```bash
   pip install requests beautifulsoup4