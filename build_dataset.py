import os
import pandas as pd

from app_config import APPS
from collectors import (
    collect_android_current,
    collect_android_uptodown_history,
    collect_ios_current,
    collect_ios_appstore_history,
)
from excel_builder import build_formatted_excel


COLUMNS = [
    "App name",
    "Platform",
    "Developer / company",
    "App category",
    "Version number",
    "Version release/update date",
    "Is current version",
    "Initial app release date",
    "Update description / release notes",
    "Standardized update categories",
    "Brief standardized summary",
    "Source of update history",
    "Notes",
]


def build_summary(df):
    total_rows = len(df)
    android_rows = (df["Platform"] == "Android").sum()
    ios_rows = (df["Platform"] == "iOS").sum()
    current_rows = (df["Is current version"] == "Yes").sum()
    history_rows = (df["Is current version"] == "No").sum()

    missing_version = df["Version number"].eq("").sum()
    missing_date = df["Version release/update date"].eq("").sum()
    missing_notes = df["Update description / release notes"].eq("").sum()

    methodology = (
        "Data was collected through a multi-source, semi-automated Python pipeline. "
        "Current iOS metadata were collected using the Apple iTunes Lookup API. "
        "Recent iOS version history was collected from public Apple App Store Version History pages where parseable. "
        "Current Android metadata were collected using google-play-scraper from Google Play. "
        "Historical Android version/date observations were collected from Uptodown old-version pages. "
        "Release notes were categorized using a rule-based Python classifier into standardized update categories."
    )

    source_map = (
        "iOS current metadata: Apple iTunes Lookup API. "
        "iOS historical version history: public Apple App Store Version History pages. "
        "Android current metadata: Google Play via google-play-scraper. "
        "Android historical version/date history: Uptodown old-version pages. "
        "Update categorization: local Python keyword/rule-based classifier."
    )

    time_series_patterns = (
        "The dataset supports analysis of update frequency and update type across apps, categories, and platforms. "
        "Mature consumer apps often show frequent maintenance-heavy updates, especially bug fixes and performance improvements. "
        "iOS version-history pages tend to provide richer release-note text, while Android historical sources more consistently provide "
        "version/date observations but often lack detailed changelog text. "
        "AI-related, personalization, monetization, and security categories should be interpreted conservatively because many app-store "
        "release notes are generic or incomplete."
    )

    data_notes = (
        "Public app-store metadata are incomplete and asymmetric across platforms. "
        "Apple Lookup API provides reliable current metadata but not complete historical version history. "
        "Apple App Store Version History pages may omit years for some historical entries, so inferred dates should be treated cautiously. "
        "Google Play metadata is current-focused and does not expose complete public version history. "
        "Uptodown provides useful Android historical version/date rows but usually does not provide detailed release notes. "
        "Missing values were retained rather than fabricated when reliable information was unavailable."
    )

    return pd.DataFrame({
        "Section": [
            "Total observations",
            "Android observations",
            "iOS observations",
            "Current-version observations",
            "Historical-version observations",
            "Missing version count",
            "Missing release/update date count",
            "Missing release notes count",
            "Approach & methodology",
            "Source map",
            "Time-series patterns",
            "Data notes & challenges",
            "GitHub repository",
        ],
        "Content": [
            total_rows,
            android_rows,
            ios_rows,
            current_rows,
            history_rows,
            missing_version,
            missing_date,
            missing_notes,
            methodology,
            source_map,
            time_series_patterns,
            data_notes,
            "https://github.com/firilanjm/app-update-history-project.git",
        ],
    })


def extract_year(date_value):
    parsed_date = pd.to_datetime(date_value, errors="coerce")
    if pd.isna(parsed_date):
        return None
    return int(parsed_date.year)


def build_cheatsheets(df):
    # A. Update Count by App & Platform
    update_counts = (
        df.groupby(["App name", "Platform"])
        .agg(Versions_Tracked=("Version number", "count"))
        .reset_index()
    )

    update_counts["Avg / Year"] = (
        update_counts["Versions_Tracked"] / 3
    ).round(1)

    update_counts = update_counts.rename(columns={
        "Versions_Tracked": "Versions Tracked"
    })

    # B. Category Frequency
    category_rows = []

    for categories in df["Standardized update categories"].fillna(""):
        for category in str(categories).split(";"):
            category = category.strip()
            if category:
                category_rows.append(category)

    if category_rows:
        category_frequency = (
            pd.DataFrame({"Category": category_rows})
            .groupby("Category")
            .size()
            .reset_index(name="Count")
            .sort_values("Count", ascending=False)
        )

        total = category_frequency["Count"].sum()
        category_frequency["% Total"] = (
            category_frequency["Count"] / total * 100
        ).round(1)
    else:
        category_frequency = pd.DataFrame(
            columns=["Category", "Count", "% Total"]
        )

    # =====================================================
    # C. Updates by Month
    # =====================================================

    monthly_df = df.copy()

    # Convert dates safely
    monthly_df["parsed_date"] = pd.to_datetime(
        monthly_df["Version release/update date"],
        errors="coerce"
    )

    # Remove rows without valid dates
    monthly_df = monthly_df.dropna(subset=["parsed_date"])

    # Extract YYYY-MM
    monthly_df["Month"] = (
        monthly_df["parsed_date"]
        .dt.to_period("M")
        .astype(str)
    )

    # Total updates per month
    updates_by_month = (
        monthly_df.groupby("Month")
        .agg(
            Total=("Version number", "count")
        )
        .reset_index()
        .sort_values("Month")
    )

    # AI-related counts per month
    ai_related = (
        monthly_df[
            monthly_df["Standardized update categories"]
            .str.contains("AI-related features", na=False)
        ]
        .groupby("Month")
        .size()
        .reset_index(name="AI-Related")
    )

    # Merge AI counts
    updates_by_month = updates_by_month.merge(
        ai_related,
        on="Month",
        how="left"
    )


    # Fill missing AI counts
    updates_by_month["AI-Related"] = (
        updates_by_month["AI-Related"]
        .fillna(0)
        .astype(int)
    )

    return update_counts, category_frequency, updates_by_month


def main():
    os.makedirs("output", exist_ok=True)

    all_rows = []

    for app in APPS:
        print(f"Collecting {app['app_name']}...")

        all_rows.extend(collect_android_current(app))
        all_rows.extend(collect_android_uptodown_history(app, max_versions=40))

        all_rows.extend(collect_ios_current(app))
        all_rows.extend(collect_ios_appstore_history(app, max_versions=40))

    df = pd.DataFrame(all_rows)

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    df = df[COLUMNS]

    df = df.drop_duplicates(
        subset=[
            "App name",
            "Platform",
            "Version number",
            "Version release/update date",
            "Source of update history",
        ],
        keep="first",
    )

    df["sort_date"] = pd.to_datetime(
        df["Version release/update date"],
        errors="coerce"
    )

    df = (
        df.sort_values(
            by=["App name", "Platform", "sort_date"],
            ascending=[True, True, False]
        )
        .drop(columns=["sort_date"])
    )

    summary_df = build_summary(df)

    update_counts_df, category_frequency_df, updates_by_month_df = build_cheatsheets(df)

    csv_path = "output/app_update_history.csv"
    excel_path = "output/app_update_history.xlsx"

    df.to_csv(csv_path, index=False)

    build_formatted_excel(
        df=df,
        update_counts_df=update_counts_df,
        category_frequency_df=category_frequency_df,
        updates_by_month_df=updates_by_month_df,
        output_path=excel_path,
        github_url="https://github.com/firilanjm/app-update-history-project.git",
    )

    print("\nDone.")
    print(f"Rows collected: {len(df)}")
    print(f"CSV saved to: {csv_path}")
    print(f"Excel saved to: {excel_path}")


if __name__ == "__main__":
    main()