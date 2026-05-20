from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from .json_io import read_json_file
from .text_utils import normalize_whitespace


def _extract_possible_items(obj: Any) -> List[Any]:
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ("noticias", "notícias", "news", "items", "data", "results", "rows"):
            if key in obj and isinstance(obj[key], list):
                return obj[key]
    return []


def _pick_first_str(d: Dict[str, Any], keys: Iterable[str]) -> Optional[str]:
    for k in keys:
        v = d.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


@dataclass
class NewsItem:
    idx: int
    title: str
    url: Optional[str] = None
    source_id: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


def load_news_items(json_path: str) -> List[NewsItem]:
    raw = read_json_file(json_path)
    items = _extract_possible_items(raw)
    result: List[NewsItem] = []

    if not items and isinstance(raw, dict):
        items = [raw]

    for i, it in enumerate(items):
        if isinstance(it, str):
            title = normalize_whitespace(it)
            if title:
                result.append(NewsItem(idx=i, title=title, raw=None))
            continue

        if not isinstance(it, dict):
            continue

        title = _pick_first_str(it, ("title", "titulo", "título", "headline", "name", "texto", "text"))
        url = _pick_first_str(it, ("url", "link", "href", "sourceUrl", "source_url"))
        source_id = _pick_first_str(it, ("id", "_id", "uuid", "newsId", "news_id"))

        if not title and url:
            title = url
        if not title:
            continue

        result.append(
            NewsItem(
                idx=i,
                title=normalize_whitespace(title),
                url=url,
                source_id=source_id,
                raw=it,
            )
        )

    return result

