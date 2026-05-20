import json
from typing import Any, Dict


def _replace_placeholders(value: str, vars: Dict[str, str]) -> str:
    out = value
    for k, v in vars.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def render_template(data: Any, vars: Dict[str, str]) -> Any:
    if isinstance(data, dict):
        return {k: render_template(v, vars) for k, v in data.items()}
    if isinstance(data, list):
        return [render_template(v, vars) for v in data]
    if isinstance(data, str):
        return _replace_placeholders(data, vars)
    return data


def parse_json_template(template_str: str) -> Dict[str, Any]:
    s = (template_str or "").strip()
    if not s:
        return {}
    try:
        parsed = json.loads(s)
    except json.JSONDecodeError as e:
        raise ValueError(f"Template inválido (não é JSON): {e}") from e
    if not isinstance(parsed, dict):
        raise ValueError("Template inválido: o JSON precisa ser um objeto (dict)")
    return parsed

