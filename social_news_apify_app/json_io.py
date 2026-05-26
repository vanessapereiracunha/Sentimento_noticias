import datetime as _dt
import glob
import json
import os
from typing import Any, List


def now_stamp() -> str:
    return _dt.datetime.now().strftime("%Y%m%d_%H%M%S")


def read_json_file(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json_file(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def list_json_files_in_dir(data_dir: str) -> List[str]:
    pattern = os.path.join(data_dir, "*.json")
    candidates = glob.glob(pattern)
    candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return candidates


def find_latest_json_in_data_dir(data_dir: str) -> str:
    candidates = list_json_files_in_dir(data_dir)
    if not candidates:
        raise FileNotFoundError(f"Nenhum .json encontrado em: {data_dir}")
    return candidates[0]
