from typing import Any, Dict, List, Optional

from .apify_client import ApifyHttpClient
from .constants import PLATFORM_DOMAINS
from .news_loader import NewsItem
from .template import parse_json_template, render_template
from .text_utils import truncate


def _extract_first_str(d: Dict[str, Any], keys: List[str]) -> Optional[str]:
    for k in keys:
        v = d.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def _build_best_effort_url(platform: str, row: Dict[str, Any]) -> Optional[str]:
    url = _extract_first_str(
        row,
        [
            "url",
            "link",
            "postUrl",
            "post_url",
            "permalink",
            "permalinkUrl",
            "permalink_url",
            "shareUrl",
            "share_url",
            "tweetUrl",
            "tweet_url",
        ],
    )
    if url:
        return url

    if platform == "instagram":
        shortcode = _extract_first_str(row, ["shortCode", "shortcode", "code"])
        if shortcode:
            return f"https://www.instagram.com/p/{shortcode}/"

    if platform in ("twitter",):
        tweet_id = _extract_first_str(row, ["id", "tweetId", "tweet_id"])
        author = _extract_first_str(row, ["author", "username", "screenName", "screen_name", "userName", "user_name"])
        if tweet_id and author:
            author = author.lstrip("@")
            return f"https://x.com/{author}/status/{tweet_id}"

    return None


def _is_platform_url(platform: str, url: str) -> bool:
    url_l = (url or "").lower()
    return any(d in url_l for d in PLATFORM_DOMAINS.get(platform, ()))


def _extract_matches_from_dataset(
    platform: str, dataset_items: List[Dict[str, Any]], max_matches: int
) -> List[Dict[str, Any]]:
    matches: List[Dict[str, Any]] = []

    for row in dataset_items:
        if not isinstance(row, dict):
            continue
        url = _build_best_effort_url(platform, row)
        if not url:
            continue
        if not _is_platform_url(platform, url):
            continue

        title = _extract_first_str(row, ["title", "name", "fullName"])
        description = _extract_first_str(row, ["description", "text", "caption", "message", "content"])
        matches.append({"url": url, "title": title, "description": description})
        if len(matches) >= max_matches:
            return matches

    return matches


def _default_query_text(item: NewsItem) -> str:
    base = item.title
    if item.url:
        base = f"{base} {item.url}"
    return truncate(base, 200)


def search_with_custom_actor(
    client: ApifyHttpClient,
    actor_id: str,
    platform: str,
    item: NewsItem,
    input_template_str: str,
    max_matches: int,
) -> Dict[str, Any]:
    template_obj = parse_json_template(input_template_str)
    vars = {
        "title": item.title,
        "url": item.url or "",
        "query": _default_query_text(item),
        "platform": platform,
    }
    actor_input = render_template(template_obj, vars)
    items_out = client.run_actor_sync_get_dataset_items(actor_id, actor_input)
    matches = _extract_matches_from_dataset(platform, items_out, max_matches=max_matches)
    return {
        "actor": actor_id,
        "platform": platform,
        "query": vars["query"],
        "found": bool(matches),
        "matches": matches,
    }

