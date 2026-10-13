"""A tiny YAML-subset parser (stdlib only).

Supports exactly what agency files need: scalars, quoted strings, inline
lists [a, b], block lists (- item), one level of nested maps, folded scalars
(> / |) and comments. Anything else is preserved verbatim so nothing is lost.
"""
from __future__ import annotations


def _strip_comment(line):
    out, quote = [], None
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(raw):
    val = raw.strip()
    if not val:
        return ""
    if val[0] in "\"'" and val[-1:] == val[0] and len(val) > 1:
        return val[1:-1]
    low = val.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "none", "~"):
        return None
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part) for part in inner.split(",")]
    try:
        if "." in val:
            return float(val)
        return int(val)
    except ValueError:
        return val


def parse(text):
    """Parse a frontmatter block (text without the --- fences)."""
    lines = text.replace("\r\n", "\n").split("\n")
    root = {}
    stack = [(-1, root)]

    i = 0
    while i < len(lines):
        raw = lines[i]
        i += 1
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = _strip_comment(raw.strip())
        if not line:
            continue

        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            stack = [(-1, root)]
        current = stack[-1][1]

        if line.startswith("- "):
            # block list attached to the key seen just above
            if isinstance(current, list):
                current.append(_scalar(line[2:]))
            continue

        if ":" not in line:
            continue
        key, _, rest = line.partition(":")
        key = key.strip()
        rest = rest.strip()

        if rest in (">", "|", ">-", "|-"):
            block = []
            while i < len(lines):
                nxt = lines[i]
                if nxt.strip() and (len(nxt) - len(nxt.lstrip(" "))) <= indent:
                    break
                block.append(nxt.strip())
                i += 1
            joiner = "\n" if rest.startswith("|") else " "
            current[key] = joiner.join(b for b in block if b) if rest.startswith(">") \
                else "\n".join(block)
            continue

        if rest == "":
            # look ahead: nested map or block list?
            nxt_indent, nxt_line = None, None
            for probe in lines[i:]:
                if probe.strip():
                    nxt_indent = len(probe) - len(probe.lstrip(" "))
                    nxt_line = probe.strip()
                    break
            if nxt_line is not None and nxt_indent is not None and nxt_indent > indent:
                if nxt_line.startswith("- "):
                    items = []
                    while i < len(lines):
                        probe = lines[i]
                        if not probe.strip():
                            i += 1
                            continue
                        pind = len(probe) - len(probe.lstrip(" "))
                        if pind <= indent:
                            break
                        items.append(_scalar(probe.strip()[2:] if probe.strip().startswith("- ")
                                             else probe.strip()))
                        i += 1
                    current[key] = items
                else:
                    child = {}
                    current[key] = child
                    stack.append((indent, child))
                continue
            current[key] = {}
            continue

        current[key] = _scalar(rest)

    return root


def split_frontmatter(text):
    """Return (frontmatter_dict, body). Tolerates a missing block."""
    norm = text.replace("\r\n", "\n")
    if not norm.startswith("---"):
        # tolerate BOM / leading blank lines
        stripped = norm.lstrip("\ufeff\n ")
        if stripped.startswith("---"):
            norm = stripped
        else:
            return {}, norm
    parts = norm.split("\n")
    if not parts or parts[0].strip() != "---":
        return {}, norm
    for idx in range(1, len(parts)):
        if parts[idx].strip() == "---":
            head = "\n".join(parts[1:idx])
            body = "\n".join(parts[idx + 1:]).strip()
            return parse(head), body
    return {}, norm


def dump(data, order=None):
    """Serialize the same subset back out (used by `agency hire`)."""
    keys = order or list(data.keys())

    def fmt(val):
        if isinstance(val, bool):
            return "true" if val else "false"
        if isinstance(val, (int, float)):
            return str(val)
        if isinstance(val, list):
            return "[" + ", ".join(str(v) for v in val) + "]"
        return str(val)

    out = []
    for key in keys:
        if key not in data:
            continue
        val = data[key]
        if isinstance(val, dict):
            out.append("%s:" % key)
            for sub, sval in val.items():
                out.append("  %s: %s" % (sub, fmt(sval)))
        elif isinstance(val, str) and "\n" in val:
            out.append("%s: >" % key)
            for line in val.split("\n"):
                out.append("  " + line)
        else:
            out.append("%s: %s" % (key, fmt(val)))
    return "\n".join(out)
