# Mobile App Update History Dataset

This project collects and analyzes version-history information for 20 mobile app-platform pairs (10 iOS apps and their corresponding Android apps) in order to study the timing, frequency, and nature of mobile app updates over time.

The dataset was constructed through a semi-automated Python pipeline combining public APIs, web scraping, and structured text processing.

---

# Apps Included

The dataset includes matched iOS/Android versions of the following apps:

- Instagram
- Spotify
- WhatsApp
- Uber
- DoorDash
- PayPal
- Amazon Shopping
- Google Maps
- Notion
- YouTube

---

# Data Sources

## iOS Sources
- Apple iTunes Lookup API
- Public Apple App Store Version History pages

## Android Sources
- Google Play metadata via `google-play-scraper`
- Uptodown historical version pages

---

# Project Structure

```text
mobile-app-update-history/
│
├── app_config.py
├── collectors.py
├── categorize.py
├── build_dataset.py
├── excel_builder.py
├── requirements.txt
├── README.md
│
└── output/
    ├── app_update_history.csv
    └── app_update_history.xlsx
```

---

# Dataset Fields

Each row in the dataset represents one app-platform-version observation.

Columns include:

- App name
- Platform
- Developer / company
- App category
- Version number
- Version release/update date
- Whether current version
- Initial app release date
- Update description / release notes
- Standardized update categories
- Brief standardized summary
- Source of update history
- Notes on data quality or missing information

---

# Excel Workbook Structure

The final Excel workbook (`app_update_history.xlsx`) contains 3 sheets.

## 1. Dataset

The main raw dataset containing one row per app-platform-version observation.

Includes:
- version numbers,
- release/update dates,
- release notes,
- standardized categories,
- source URLs,
- and notes on missing or incomplete metadata.

---

## 2. Summary

Contains analytical summary tables and visualizations.

### A. Update Count by App & Platform

Summarizes:
- number of versions tracked,
- platform coverage,
- average update frequency.

### B. Category Frequency

Shows the frequency distribution of standardized update categories such as:
- bug fixes,
- new features,
- personalization,
- privacy changes,
- AI-related updates,
- and monetization updates.

### C. Updates by Month

Provides aggregate monthly update activity across all sampled apps for exploratory time-series analysis.

### Included Visualizations

The Summary sheet also includes:
- a horizontal bar chart for update-category frequency,
- and a line chart for aggregate monthly update activity.

---

## 3. Methodology & Insights

Documents:
- data-collection methodology,
- APIs and scraping tools used,
- processing pipeline,
- time-series observations,
- interesting patterns,
- and data-quality challenges.

This sheet also discusses:
- platform differences between iOS and Android metadata,
- missing-value handling,
- reproducibility considerations,
- and limitations of public app-store data sources.

---

# Methodology

The dataset was collected through a semi-automated Python pipeline using:
- `requests`
- `BeautifulSoup`
- `pandas`
- `openpyxl`
- `google-play-scraper`

Release notes were categorized using a deterministic rule-based text-classification system.

The final automated pipeline intentionally uses deterministic rule-based text classification rather than an external LLM API. This design improves reproducibility, interpretability, transparency, and auditability of the categorization process.

LLMs were used only for development assistance, debugging, and workflow refinement — not as part of the final automated dataset-generation pipeline.

---

# Time-Series and Interesting Patterns

## 1. Maintenance-heavy updates dominate over time

Apps such as Instagram, WhatsApp, Spotify, and YouTube frequently publish recurring stability fixes, compatibility updates, and performance optimizations. This reflects the operational reality of large-scale consumer applications that must continuously maintain reliability across devices, operating-system versions, and user environments.

## 2. Update activity varies across months

The number of app updates differs across months rather than remaining constant over time. Some periods contain noticeably more updates, which may reflect maintenance periods, coordinated release schedules, or periods of increased product development activity.

## 3. Feature-oriented updates appear less frequently but are more content-rich

Feature-oriented updates occur less frequently than maintenance updates, but they typically contain longer release notes and broader product changes. This suggests a release strategy in which small maintenance updates occur continuously, while larger feature releases are deployed periodically.

## 4. Explicit AI terminology remains relatively rare

Explicit AI-related terminology appears infrequently in public release notes. This suggests that AI functionality is often embedded within broader product updates, or that companies do not explicitly market backend AI and machine-learning improvements in app-store changelogs unless they are directly user-facing.

---

# Data Notes & Challenges

- Neither the Apple iTunes Lookup API nor Google Play metadata sources provide a complete official public historical version-history API. As a result, multiple public sources had to be combined to construct the dataset.

- Some historical sources provide version numbers and release dates but do not provide detailed release notes or changelogs. This creates metadata incompleteness across observations.

- Public app-store metadata availability differs across platforms. iOS sources generally provide richer release-note text, while Android historical sources provide stronger version/date coverage.

- Missing values were retained transparently rather than fabricated in order to preserve research integrity and reproducibility.

- The dataset should be interpreted as a reproducible public-source dataset rather than a complete official archive of all app updates.

---

# Reproducibility

To regenerate the dataset:

```bash
python build_dataset.py
```

The pipeline automatically:
1. collects app metadata,
2. processes release notes,
3. builds summary tables,
4. generates charts,
5. and exports the final Excel workbook.