from typing import Any, Dict, List

from .apify_client import ApifyHttpClient
from .constants import PLATFORM_DOMAINS
from .news_loader import NewsItem
from .text_utils import truncate


def build_google_query(platform: str, item: NewsItem) -> str:
    domains = PLATFORM_DOMAINS[platform]
    site_part = " OR ".join([f"site:{d}" for d in domains])

    title = truncate(item.title, 140)
    if item.url:
        return f'({site_part}) ("{title}" OR {item.url})'
    return f'({site_part}) "{title}"'


def _extract_organic_results(page: Dict[str, Any]) -> List[Dict[str, Any]]:
    for key in ("organicResults", "organic_results", "results"):
        v = page.get(key)
        if isinstance(v, list) and all(isinstance(x, dict) for x in v):
            return v
    return []


def _is_platform_url(platform: str, url: str) -> bool:
    url_l = (url or "").lower()
    return any(d in url_l for d in PLATFORM_DOMAINS.get(platform, ()))


def find_matches_in_pages(platform: str, pages: List[Dict[str, Any]], max_matches: int) -> List[Dict[str, Any]]:
    matches: List[Dict[str, Any]] = []

    for page in pages:
        for r in _extract_organic_results(page):
            url = r.get("url") or r.get("link") or ""
            if not isinstance(url, str) or not url:
                continue
            if not _is_platform_url(platform, url):
                continue

            matches.append(
                {
                    "url": url,
                    "title": r.get("title"),
                    "description": r.get("description"),
                }
            )
            if len(matches) >= max_matches:
                return matches

    return matches


def search_one(
    client: ApifyHttpClient,
    actor_id: str,
    platform: str,
    item: NewsItem,
    country_code: str,
    language_code: str,
    results_per_page: int,
    max_pages_per_query: int,
    max_matches: int,
) -> Dict[str, Any]:
    query = build_google_query(platform, item)
    actor_input = {
        "queries": query,
        "maxPagesPerQuery": max_pages_per_query,
        "resultsPerPage": results_per_page,
        "countryCode": country_code,
        "languageCode": language_code,
        "maxConcurrency": 1,
        "mobileResults": False,
        "saveHtml": False,
        "saveHtmlToKeyValueStore": False,
        "includeUnfilteredResults": False,
    }
    pages = client.run_actor_sync_get_dataset_items(actor_id, actor_input)
    matches = find_matches_in_pages(platform, pages, max_matches=max_matches)
    return {
        "actor": actor_id,
        "platform": platform,
        "query": query,
        "found": bool(matches),
        "matches": matches,
    }
