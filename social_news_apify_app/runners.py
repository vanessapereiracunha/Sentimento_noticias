import time
from typing import Any, Dict, List, Optional

from .apify_client import ApifyHttpClient
from .news_loader import NewsItem
from .actor_search import search_with_custom_actor
from .search_google import search_one as search_one_google


def run_news_first(
    client: ApifyHttpClient,
    news: List[NewsItem],
    platforms: List[str],
    google_actor_id: str,
    platform_actor_ids: Dict[str, str],
    platform_input_templates: Dict[str, str],
    country_code: str,
    language_code: str,
    results_per_page: int,
    max_pages_per_query: int,
    max_matches: int,
    sleep_s: float,
) -> Dict[str, Any]:
    out_items: List[Dict[str, Any]] = []

    for item in news:
        item_out: Dict[str, Any] = {
            "idx": item.idx,
            "id": item.source_id,
            "sourceFile": item.source_file,
            "sourceIdx": item.source_idx,
            "title": item.title,
            "url": item.url,
            "platforms": {},
        }

        for p in platforms:
            actor_id = platform_actor_ids.get(p) or google_actor_id
            template_str = (platform_input_templates.get(p) or "").strip()

            if actor_id != google_actor_id and not template_str:
                raise RuntimeError(
                    f"Template obrigatório para a plataforma '{p}' quando usar actor específico ({actor_id}). "
                    f"Defina APIFY_{p.upper()}_INPUT_TEMPLATE no .env."
                )

            if actor_id == google_actor_id or not template_str:
                item_out["platforms"][p] = search_one_google(
                    client=client,
                    actor_id=google_actor_id,
                    platform=p,
                    item=item,
                    country_code=country_code,
                    language_code=language_code,
                    results_per_page=results_per_page,
                    max_pages_per_query=max_pages_per_query,
                    max_matches=max_matches,
                )
            else:
                item_out["platforms"][p] = search_with_custom_actor(
                    client=client,
                    actor_id=actor_id,
                    platform=p,
                    item=item,
                    input_template_str=template_str,
                    max_matches=max_matches,
                )
            if sleep_s > 0:
                time.sleep(sleep_s)

        out_items.append(item_out)

    return {"mode": "news-first", "items": out_items}


def run_platform_first(
    client: ApifyHttpClient,
    news: List[NewsItem],
    platforms: List[str],
    google_actor_id: str,
    platform_actor_ids: Dict[str, str],
    platform_input_templates: Dict[str, str],
    country_code: str,
    language_code: str,
    results_per_page: int,
    max_pages_per_query: int,
    max_matches: int,
    sleep_s: float,
) -> Dict[str, Any]:
    out_items: List[Dict[str, Any]] = [
        {
            "idx": n.idx,
            "id": n.source_id,
            "sourceFile": n.source_file,
            "sourceIdx": n.source_idx,
            "title": n.title,
            "url": n.url,
            "platforms": {},
        }
        for n in news
    ]
    idx_to_item = {n.idx: n for n in news}

    for p in platforms:
        for row in out_items:
            n = idx_to_item[row["idx"]]
            actor_id = platform_actor_ids.get(p) or google_actor_id
            template_str = (platform_input_templates.get(p) or "").strip()

            if actor_id != google_actor_id and not template_str:
                raise RuntimeError(
                    f"Template obrigatório para a plataforma '{p}' quando usar actor específico ({actor_id}). "
                    f"Defina APIFY_{p.upper()}_INPUT_TEMPLATE no .env."
                )

            if actor_id == google_actor_id or not template_str:
                row["platforms"][p] = search_one_google(
                    client=client,
                    actor_id=google_actor_id,
                    platform=p,
                    item=n,
                    country_code=country_code,
                    language_code=language_code,
                    results_per_page=results_per_page,
                    max_pages_per_query=max_pages_per_query,
                    max_matches=max_matches,
                )
            else:
                row["platforms"][p] = search_with_custom_actor(
                    client=client,
                    actor_id=actor_id,
                    platform=p,
                    item=n,
                    input_template_str=template_str,
                    max_matches=max_matches,
                )
            if sleep_s > 0:
                time.sleep(sleep_s)

    return {"mode": "platform-first", "items": out_items}
