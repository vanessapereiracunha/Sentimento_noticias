import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List

from .constants import APIFY_BASE_URL


class ApifyHttpClient:
    def __init__(self, token: str, timeout_s: int = 300) -> None:
        self._token = token
        self._timeout_s = timeout_s

    def run_actor_sync_get_dataset_items(self, actor_id: str, actor_input: Dict[str, Any]) -> List[Dict[str, Any]]:
        endpoint = f"{APIFY_BASE_URL}/acts/{urllib.parse.quote(actor_id, safe='~')}/run-sync-get-dataset-items"
        url = f"{endpoint}?token={urllib.parse.quote(self._token)}"
        body = json.dumps(actor_input).encode("utf-8")
        req = urllib.request.Request(url=url, data=body, method="POST")
        req.add_header("Content-Type", "application/json; charset=utf-8")
        req.add_header("Accept", "application/json")

        try:
            with urllib.request.urlopen(req, timeout=self._timeout_s) as resp:
                payload = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")
            except Exception:
                detail = ""
            raise RuntimeError(f"Apify HTTP {e.code}: {detail or str(e)}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Erro de rede ao chamar Apify: {e}") from e

        try:
            data = json.loads(payload)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Resposta inválida do Apify (não é JSON): {payload[:500]}") from e

        if not isinstance(data, list):
            raise RuntimeError(f"Resposta inesperada do Apify: esperado lista, veio {type(data).__name__}")

        out: List[Dict[str, Any]] = []
        for row in data:
            if isinstance(row, dict):
                out.append(row)
        return out

