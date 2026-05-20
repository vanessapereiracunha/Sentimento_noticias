from typing import Dict, Tuple

APIFY_BASE_URL = "https://api.apify.com/v2"
GOOGLE_SEARCH_ACTOR_ID = "apify~google-search-scraper"

PLATFORM_DOMAINS: Dict[str, Tuple[str, ...]] = {
    "instagram": ("instagram.com",),
    "facebook": ("facebook.com", "fb.com"),
    "twitter": ("twitter.com", "x.com"),
}

