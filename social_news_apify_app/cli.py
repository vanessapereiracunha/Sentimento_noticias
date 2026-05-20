import argparse
import datetime as _dt
import os
import sys
import time
from typing import Any, Dict, List

from .apify_client import ApifyHttpClient
from .constants import GOOGLE_SEARCH_ACTOR_ID, PLATFORM_DOMAINS
from .env_loader import load_dotenv
from .json_io import find_latest_json_in_data_dir, now_stamp, write_json_file
from .news_loader import load_news_items
from .runners import run_news_first, run_platform_first


def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="social_news_apify.py",
        description="Lê notícias de um JSON e verifica se aparecem em Instagram/Facebook/Twitter (via Apify + Google Search).",
    )
    p.add_argument("--input", "-i", dest="input_path", default=None, help="Caminho do arquivo .json")
    p.add_argument(
        "--data-dir",
        dest="data_dir",
        default="data",
        help="Diretório para buscar o .json mais recente quando --input não for passado (padrão: data)",
    )
    p.add_argument(
        "--output",
        "-o",
        dest="output_path",
        default=None,
        help="Caminho do JSON de saída (padrão: output/social_matches_YYYYMMDD_HHMMSS.json)",
    )
    p.add_argument("--token", dest="token", default=None, help="Apify token (ou use APIFY_TOKEN)")
    p.add_argument(
        "--google-actor-id",
        dest="google_actor_id",
        default=None,
        help="Actor ID do Apify para busca no Google (ou use APIFY_GOOGLE_SEARCH_ACTOR_ID)",
    )
    p.add_argument(
        "--platforms",
        dest="platforms",
        default="instagram,facebook,twitter",
        help="Lista separada por vírgulas: instagram,facebook,twitter",
    )
    p.add_argument(
        "--mode",
        choices=("news-first", "platform-first"),
        default="news-first",
        help="Ordem de busca: por notícia (padrão) ou por plataforma",
    )
    p.add_argument("--sleep", dest="sleep_s", type=float, default=0.0, help="Pausa (segundos) entre buscas")
    p.add_argument("--country", dest="country_code", default="br", help="countryCode do Google (padrão: br)")
    p.add_argument("--lang", dest="language_code", default="pt-BR", help="languageCode do Google (padrão: pt-BR)")
    p.add_argument("--results-per-page", dest="results_per_page", type=int, default=10)
    p.add_argument("--max-pages", dest="max_pages_per_query", type=int, default=1)
    p.add_argument("--max-matches", dest="max_matches", type=int, default=3)
    return p.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)

    load_dotenv()
    load_dotenv("example_env")
    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("ERRO: defina o token com --token ou na variável de ambiente APIFY_TOKEN", file=sys.stderr)
        return 2

    google_actor_id = args.google_actor_id or os.environ.get("APIFY_GOOGLE_SEARCH_ACTOR_ID") or GOOGLE_SEARCH_ACTOR_ID
    platform_actor_ids: Dict[str, str] = {
        "instagram": os.environ.get("APIFY_INSTAGRAM_ACTOR_ID", "").strip(),
        "facebook": os.environ.get("APIFY_FACEBOOK_ACTOR_ID", "").strip(),
        "twitter": os.environ.get("APIFY_TWITTER_ACTOR_ID", "").strip(),
    }
    platform_input_templates: Dict[str, str] = {
        "instagram": os.environ.get("APIFY_INSTAGRAM_INPUT_TEMPLATE", ""),
        "facebook": os.environ.get("APIFY_FACEBOOK_INPUT_TEMPLATE", ""),
        "twitter": os.environ.get("APIFY_TWITTER_INPUT_TEMPLATE", ""),
    }

    input_path = args.input_path
    if not input_path:
        try:
            input_path = find_latest_json_in_data_dir(args.data_dir)
        except FileNotFoundError as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 2

    if not os.path.exists(input_path):
        print(f"ERRO: arquivo não existe: {input_path}", file=sys.stderr)
        return 2

    news = load_news_items(input_path)
    if not news:
        print(f"ERRO: não consegui extrair notícias do JSON: {input_path}", file=sys.stderr)
        return 2

    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
    invalid = [p for p in platforms if p not in PLATFORM_DOMAINS]
    if invalid:
        print(f"ERRO: plataformas inválidas: {', '.join(invalid)}", file=sys.stderr)
        return 2

    out_dir = os.path.dirname(args.output_path) if args.output_path else os.path.join("output")
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    output_path = args.output_path or os.path.join(out_dir, f"social_matches_{now_stamp()}.json")

    client = ApifyHttpClient(token=token, timeout_s=300)

    meta: Dict[str, Any] = {
        "generatedAt": _dt.datetime.now().isoformat(),
        "inputPath": input_path,
        "actor": google_actor_id,
        "countryCode": args.country_code,
        "languageCode": args.language_code,
        "resultsPerPage": args.results_per_page,
        "maxPagesPerQuery": args.max_pages_per_query,
        "platforms": platforms,
    }

    t0 = time.time()
    if args.mode == "news-first":
        data = run_news_first(
            client=client,
            news=news,
            platforms=platforms,
            google_actor_id=google_actor_id,
            platform_actor_ids=platform_actor_ids,
            platform_input_templates=platform_input_templates,
            country_code=args.country_code,
            language_code=args.language_code,
            results_per_page=args.results_per_page,
            max_pages_per_query=args.max_pages_per_query,
            max_matches=args.max_matches,
            sleep_s=args.sleep_s,
        )
    else:
        data = run_platform_first(
            client=client,
            news=news,
            platforms=platforms,
            google_actor_id=google_actor_id,
            platform_actor_ids=platform_actor_ids,
            platform_input_templates=platform_input_templates,
            country_code=args.country_code,
            language_code=args.language_code,
            results_per_page=args.results_per_page,
            max_pages_per_query=args.max_pages_per_query,
            max_matches=args.max_matches,
            sleep_s=args.sleep_s,
        )
    elapsed_s = round(time.time() - t0, 3)

    payload = {"meta": meta, "elapsedSeconds": elapsed_s, **data}
    write_json_file(output_path, payload)
    print(f"OK: {len(news)} notícia(s) processada(s). Saída: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
