import re


def classify_update(text):
    if not text or not isinstance(text, str):
        return ["Other"]

    original_text = text
    text = text.lower()
    categories = []

    if any(w in text for w in [
        "bug", "fix", "fixed", "crash", "stability",
        "performance", "improvement", "improvements", "reliable"
    ]):
        categories.append("Bug fixes / performance improvements")

    if any(w in text for w in [
        "design", "ui", "interface", "layout", "visual",
        "redesign", "homepage", "navigation"
    ]):
        categories.append("UI / design changes")

    if any(w in text for w in [
        "privacy", "data policy", "tracking", "permission",
        "consent", "policy"
    ]):
        categories.append("Privacy / data policy changes")

    if (
        re.search(r"\bai\b", original_text, re.IGNORECASE)
        or "artificial intelligence" in text
        or "machine learning" in text
        or "generative ai" in text
        or "ai-powered" in text
        or "ai powered" in text
    ):
        categories.append("AI-related features")

    if any(w in text for w in [
        "payment", "pay", "checkout", "subscription",
        "premium", "billing", "wallet", "cash back", "offer"
    ]):
        categories.append("Payments / monetization")

    if any(w in text for w in [
        "recommend", "recommendation", "personalized",
        "personalised", "for you", "discover", "feed"
    ]):
        categories.append("Personalization / recommendations")

    if any(w in text for w in [
        "security", "login", "password", "authentication",
        "2fa", "two-factor", "account safety"
    ]):
        categories.append("Security / account safety")

    if any(w in text for w in [
        "sdk", "api", "developer", "integration"
    ]):
        categories.append("SDK / API / developer integration")

    if any(w in text for w in [
        "new", "feature", "introducing", "added",
        "now you can", "support for", "brings"
    ]):
        categories.append("New product feature")

    return sorted(set(categories)) if categories else ["Other"]


def summarize_update(release_notes, categories):
    if not release_notes or not isinstance(release_notes, str):
        return "No release notes available."

    if categories == ["Bug fixes / performance improvements"]:
        return "Routine maintenance update focused on bug fixes, stability, or performance."

    if categories == ["Other"]:
        return "Release notes unavailable or not specific enough for detailed classification."

    return "Update categorized as: " + "; ".join(categories) + "."