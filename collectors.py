import re
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from google_play_scraper import app as google_play_app
from dateutil import parser as date_parser

from categorize import classify_update, summarize_update


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def clean_text(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def format_google_play_date(value):
    if value is None or value == "":
        return ""

    if isinstance(value, int):
        return datetime.fromtimestamp(value, tz=timezone.utc).strftime("%Y-%m-%d")

    return str(value)


def normalize_date(date_text):
    if not date_text:
        return ""

    date_text = clean_text(date_text)

    try:
        return date_parser.parse(date_text, fuzzy=True).date().isoformat()
    except Exception:
        return date_text


def make_row(
    app_info,
    platform,
    version,
    date,
    is_current,
    release_notes,
    source_url,
    notes,
    developer=None,
    category=None,
    initial_release_date="",
):
    categories = classify_update(release_notes)
    return {
        "App name": app_info["app_name"],
        "Platform": platform,
        "Developer / company": developer or app_info["company"],
        "App category": category or app_info["category"],
        "Version number": version or "",
        "Version release/update date": date or "",
        "Is current version": is_current,
        "Initial app release date": initial_release_date or "",
        "Update description / release notes": release_notes or "",
        "Standardized update categories": "; ".join(categories),
        "Brief standardized summary": summarize_update(release_notes, categories),
        "Source of update history": source_url or "",
        "Notes": notes or "",
    }


def collect_android_current(app_info):
    try:
        result = google_play_app(app_info["android_id"], lang="en", country="us")

        return [make_row(
            app_info=app_info,
            platform="Android",
            version=result.get("version", ""),
            date=format_google_play_date(result.get("updated", "")),
            is_current="Yes",
            release_notes=result.get("recentChanges", ""),
            source_url=f"https://play.google.com/store/apps/details?id={app_info['android_id']}",
            notes=(
                "Current Android metadata collected using google-play-scraper. "
                "Google Play metadata is current-focused and does not provide full public version history."
            ),
            developer=result.get("developer", app_info["company"]),
            category=result.get("genre", app_info["category"]),
            initial_release_date=result.get("released", ""),
        )]

    except Exception as error:
        print(f"Android current failed for {app_info['app_name']}: {error}")
        return []


def collect_ios_current(app_info):
    url = f"https://itunes.apple.com/lookup?id={app_info['ios_id']}&country=us"

    try:
        response = requests.get(url, headers=HEADERS, timeout=25)
        response.raise_for_status()
        data = response.json()

        if data.get("resultCount", 0) == 0:
            return []

        result = data["results"][0]

        return [make_row(
            app_info=app_info,
            platform="iOS",
            version=result.get("version", ""),
            date=normalize_date(result.get("currentVersionReleaseDate", "")),
            is_current="Yes",
            release_notes=result.get("releaseNotes", ""),
            source_url=result.get("trackViewUrl", f"https://apps.apple.com/app/id{app_info['ios_id']}"),
            notes=(
                "Current iOS metadata collected using Apple Lookup API. "
                "The Lookup API is reliable for current metadata but not complete historical version history."
            ),
            developer=result.get("artistName", app_info["company"]),
            category=result.get("primaryGenreName", app_info["category"]),
            initial_release_date=normalize_date(result.get("releaseDate", "")),
        )]

    except Exception as error:
        print(f"iOS current failed for {app_info['app_name']}: {error}")
        return []


def collect_android_uptodown_history(app_info, max_versions=40):
    """
    Collects Android historical version/date observations from Uptodown old-version pages.
    Release notes are usually not available, but version and date are useful for frequency analysis.
    """
    rows = []
    url = f"https://{app_info['uptodown_slug']}.en.uptodown.com/android/versions"

    try:
        response = requests.get(url, headers=HEADERS, timeout=30)

        if response.status_code != 200:
            print(f"Uptodown failed {app_info['app_name']}: HTTP {response.status_code}")
            return rows

        soup = BeautifulSoup(response.text, "lxml")
        text = soup.get_text("\n", strip=True)

        # Strong pattern for Uptodown rows:
        # version + date. It intentionally captures many version forms.
        pattern = re.compile(
            r"(?P<version>\b\d+\.\d+(?:\.\d+){0,6}\b)"
            r".{0,120}?"
            r"(?P<date>"
            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"[a-z]*\s+\d{1,2},\s+\d{4})",
            re.IGNORECASE | re.DOTALL
        )

        matches = list(pattern.finditer(text))
        seen = set()

        for match in matches:
            version = clean_text(match.group("version"))
            date = normalize_date(match.group("date"))

            key = (version, date)
            if key in seen:
                continue
            seen.add(key)

            rows.append(make_row(
                app_info=app_info,
                platform="Android",
                version=version,
                date=date,
                is_current="No",
                release_notes="",
                source_url=url,
                notes=(
                    "Historical Android version/date observation collected from Uptodown old-version page. "
                    "Release notes are not available from the listing page."
                ),
            ))

            if len(rows) >= max_versions:
                break

        time.sleep(1)
        return rows

    except Exception as error:
        print(f"Uptodown history failed for {app_info['app_name']}: {error}")
        return rows


def infer_year_for_month_day(month_day_text):
    """
    Apple sometimes displays history dates as 'Apr 9' with no year.
    This assigns the most plausible recent year.
    """
    current_year = datetime.now().year

    try:
        parsed = datetime.strptime(f"{month_day_text} {current_year}", "%b %d %Y")
        if parsed.date() > datetime.now().date():
            parsed = parsed.replace(year=current_year - 1)
        return parsed.date().isoformat()
    except Exception:
        return month_day_text


def collect_ios_appstore_history(app_info, max_versions=40):
    """
    Collects iOS historical version rows from the public App Store page.
    This works when the Version History section is visible in the returned HTML.
    """
    rows = []
    url = f"https://apps.apple.com/us/app/id{app_info['ios_id']}"

    try:
        response = requests.get(url, headers=HEADERS, timeout=30)

        if response.status_code != 200:
            print(f"Apple App Store history failed {app_info['app_name']}: HTTP {response.status_code}")
            return rows

        soup = BeautifulSoup(response.text, "lxml")
        text = soup.get_text("\n", strip=True)

        if "Version History" in text:
            text = text.split("Version History", 1)[1]

        # Captures patterns like:
        # 428.1.0 May 4
        # 9.1.44 Apr 29
        pattern = re.compile(
            r"(?P<version>\b\d+\.\d+(?:\.\d+){0,5}\b)"
            r"\s+"
            r"(?P<date>(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"[a-z]*\s+\d{1,2})",
            re.IGNORECASE
        )

        matches = list(pattern.finditer(text))
        seen = set()

        for i, match in enumerate(matches):
            version = clean_text(match.group("version"))
            raw_date = clean_text(match.group("date"))
            date = infer_year_for_month_day(raw_date[:3].title() + raw_date[3:])

            key = (version, date)
            if key in seen:
                continue
            seen.add(key)

            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else start + 1000
            release_notes = clean_text(text[start:end])

            # Avoid huge noisy notes
            release_notes = release_notes[:1200]

            rows.append(make_row(
                app_info=app_info,
                platform="iOS",
                version=version,
                date=date,
                is_current="No",
                release_notes=release_notes,
                source_url=url,
                notes=(
                    "Historical iOS version collected from public Apple App Store Version History page. "
                    "When Apple displayed month/day only, year was inferred from current date; manually verify if exact year is critical."
                ),
            ))

            if len(rows) >= max_versions:
                break

        time.sleep(1)
        return rows

    except Exception as error:
        print(f"iOS App Store history failed for {app_info['app_name']}: {error}")
        return rows