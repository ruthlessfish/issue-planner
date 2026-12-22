"""Front matter: a leading `---` block of `key: value` lines.

Values are scalars (int, string, optionally double-quoted) or inline lists `[a, b]`.
Nothing is nested.
"""
import re

_INT = re.compile(r"^-?\d+$")


def _scalar(raw: str):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        return raw[1:-1].replace('\\"', '"')
    if _INT.match(raw):
        return int(raw)
    return raw


def _value(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part) for part in _split_list(inner)]
    return _scalar(raw)


def _split_list(inner: str) -> list[str]:
    parts, cur, quoted = [], "", False
    for ch in inner:
        if ch == '"':
            quoted = not quoted
        if ch == "," and not quoted:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def parse(text: str) -> tuple[dict, str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta = {}
    for i in range(1, len(lines)):
        line = lines[i].rstrip("\n")
        if line.strip() == "---":
            return meta, "".join(lines[i + 1:])
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, raw = line.partition(":")
        if not sep:
            continue
        meta[key.strip()] = _value(raw)
    return {}, text  # unterminated block: treat as no front matter


def _fmt_scalar(v) -> str:
    s = str(v)
    if isinstance(v, int):
        return s
    if s == "" or any(c in s for c in ':,[]"#') or s != s.strip() or _INT.match(s):
        return '"' + s.replace('"', '\\"') + '"'
    return s


def dump(meta: dict, body: str) -> str:
    out = ["---\n"]
    for k, v in meta.items():
        if isinstance(v, list):
            out.append(f"{k}: [{', '.join(_fmt_scalar(x) for x in v)}]\n")
        else:
            out.append(f"{k}: {_fmt_scalar(v)}\n")
    out.append("---\n")
    return "".join(out) + body
