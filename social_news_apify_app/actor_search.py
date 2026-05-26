import re
import urllib.parse
from typing import Any, Dict, List, Optional, Set

from .apify_client import ApifyHttpClient
from .constants import PLATFORM_DOMAINS
from .news_loader import NewsItem
from .template import parse_json_template, render_template
from .text_utils import normalize_whitespace, truncate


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


_PT_STOPWORDS: Set[str] = {
    "a",
    "o",
    "os",
    "as",
    "um",
    "uma",
    "uns",
    "umas",
    "de",
    "da",
    "do",
    "das",
    "dos",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "e",
    "ou",
    "para",
    "por",
    "com",
    "sem",
    "que",
    "é",
    "ser",
    "ao",
    "aos",
    "à",
    "às",
}


def _tokenize(text: str) -> List[str]:
    t = normalize_whitespace(text).lower()
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    parts = [p for p in t.split(" ") if p]
    return [p for p in parts if len(p) >= 4 and p not in _PT_STOPWORDS]


def _looks_like_match(item: NewsItem, row: Dict[str, Any]) -> bool:
    url = (item.url or "").strip()
    if url:
        blob = json_like_blob(row)
        if url.lower() in blob:
            return True

    title_tokens = _tokenize(item.title)
    if not title_tokens:
        return False

    blob = json_like_blob(row)
    hits = sum(1 for tok in title_tokens if tok in blob)
    needed = 3 if len(title_tokens) >= 6 else 2
    return hits >= needed


def json_like_blob(row: Dict[str, Any]) -> str:
    parts: List[str] = []
    for k in (
        "title",
        "name",
        "fullName",
        "description",
        "text",
        "caption",
        "message",
        "content",
        "postText",
        "tweetText",
        "tweet",
    ):
        v = row.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    return normalize_whitespace(" ".join(parts)).lower()


def _extract_matches_from_dataset(
    platform: str, item: NewsItem, dataset_items: List[Dict[str, Any]], max_matches: int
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

        if not _looks_like_match(item, row):
            continue

        title = _extract_first_str(row, ["title", "name", "fullName"])
        description = _extract_first_str(row, ["description", "text", "caption", "message", "content", "postText", "tweetText"])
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
    q = _default_query_text(item)
    vars = {
        "title": item.title,
        "url": item.url or "",
        "query": q,
        "query_urlencoded": urllib.parse.quote(q),
        "title_urlencoded": urllib.parse.quote(item.title),
        "url_urlencoded": urllib.parse.quote(item.url or ""),
        "platform": platform,
    }
    actor_input = render_template(template_obj, vars)
    items_out = client.run_actor_sync_get_dataset_items(actor_id, actor_input)
    matches = _extract_matches_from_dataset(platform, item, items_out, max_matches=max_matches)
    return {
        "actor": actor_id,
        "platform": platform,
        "query": vars["query"],
        "found": bool(matches),
        "matches": matches,
    }
