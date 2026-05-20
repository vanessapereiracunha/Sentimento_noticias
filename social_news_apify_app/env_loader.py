import os
from typing import Dict, Optional


def _parse_env_line(line: str) -> Optional[Dict[str, str]]:
    s = line.strip()
    if not s:
        return None
    if s.startswith("#"):
        return None
    if "=" not in s:
        return None
    key, value = s.split("=", 1)
    key = key.strip()
    if not key:
        return None
    value = value.strip()
    if len(value) >= 2 and ((value[0] == value[-1] == '"') or (value[0] == value[-1] == "'")):
        value = value[1:-1]
    return {key: value}


def load_dotenv(path: str = ".env", override: bool = False) -> None:
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parsed = _parse_env_line(line)
            if not parsed:
                continue
            for k, v in parsed.items():
                if not override and k in os.environ:
                    continue
                os.environ[k] = v

