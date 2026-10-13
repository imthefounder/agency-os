"""Parsers for the read-only connectors: mail headers and calendar files.

Pure functions, no network, no IMAP server needed to test them.
"""
from __future__ import annotations

import email
import email.utils
import re
from datetime import datetime, timedelta, timezone


def parse_fetch_response(pairs, limit=20):
    """IMAP FETCH gives us [(b'1 (RFC822...', b'raw message'), ...].

    Returns a list of dicts, newest first is the caller's job - IMAP gives them
    in whatever order it likes.
    """
    out = []
    for raw_num, raw_msg in pairs:
        if raw_msg is None:
            continue
        number = re.match(rb"\s*(\d+)", raw_num or b"")
        uid = int(number.group(1)) if number else None
        try:
            msg = email.message_from_bytes(raw_msg)
        except Exception:                                    # noqa: BLE001
            continue
        subject = str(msg.get("Subject") or "(no subject)")
        subject = " ".join(subject.replace("\n", " ").replace("\r", " ").split())
        sender = str(msg.get("From") or "")
        who, addr = email.utils.parseaddr(sender)
        when = str(msg.get("Date") or "")
        stamp = None
        try:
            stamp = email.utils.parsedate_to_datetime(when)
        except Exception:                                    # noqa: BLE001
            stamp = None
        out.append({
            "uid": uid,
            "from": who or addr or "(unknown)",
            "address": addr,
            "subject": subject[:180],
            "date": stamp.isoformat() if stamp else when,
            "unread": "\\Seen" not in str(raw_num),
            "snippet": body_snippet(msg),
        })
        if len(out) >= limit:
            break
    return out


def body_snippet(msg, limit=200):
    """First readable line or two of the message body."""
    text = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    text = part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8", "replace")
                except Exception:                            # noqa: BLE001
                    text = ""
                if text:
                    break
    else:
        try:
            text = msg.get_payload(decode=True).decode(
                msg.get_content_charset() or "utf-8", "replace")
        except Exception:                                    # noqa: BLE001
            text = str(msg.get_payload() or "")
    clean = re.sub(r"\s+", " ", text or "").strip()
    return clean[:limit]


def unfold(text):
    """ICS files wrap long lines with a leading space."""
    return re.sub(r"\r?\n[ \t]", "", text or "")


def parse_ics(text, limit=20, now=None):
    """Minimal VEVENT reader: enough for 'what is on my calendar'."""
    now = now or datetime.now(timezone.utc)
    text = unfold(text)
    events = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        fields = {}
        for line in block.splitlines():
            if ":" not in line:
                continue
            key, _, value = line.partition(":")
            key = key.split(";")[0].strip().upper()
            fields.setdefault(key, value.strip())
        start = parse_when(fields.get("DTSTART"))
        if start is None:
            continue
        summary = fields.get("SUMMARY", "(no title)")
        events.append({
            "start": start,
            "end": parse_when(fields.get("DTEND")) or start,
            "title": unescape(summary)[:160],
            "location": unescape(fields.get("LOCATION", ""))[:120],
            "organizer": unescape(fields.get("ORGANIZER", ""))[:120],
            "all_day": "VALUE=DATE" in block.upper()[:400],
        })
    upcoming = [e for e in events if e["end"] >= now]
    upcoming.sort(key=lambda e: e["start"])
    return upcoming[:limit]


def parse_when(value):
    if not value:
        return None
    value = value.strip().rstrip("Z")
    for fmt in ("%Y%m%dT%H%M%S", "%Y%m%d"):
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def unescape(text):
    return (text or "").replace("\\,", ",").replace("\\n", " ").replace("\\;", ";")


def daily_digest(messages, events):
    """A short, plain summary she can read in ten seconds."""
    unread = [m for m in messages if m.get("unread")]
    lines = []
    if unread:
        lines.append("%d unread of %d in the recent inbox:" %
                     (len(unread), len(messages)))
        for m in unread[:6]:
            lines.append("  - %s: %s" % (m.get("from", "?"), m.get("subject", "")))
    elif messages:
        lines.append("No unread mail in the %d most recent messages." % len(messages))
    else:
        lines.append("No mail read (IMAP not configured, or the folder is empty).")
    if events:
        lines.append("")
        lines.append("%d upcoming event(s):" % len(events))
        for e in events[:6]:
            lines.append("  - %s  %s%s" % (e["start"].strftime("%a %d %b %H:%M"),
                                           e["title"],
                                           (" @ " + e["location"]) if e["location"] else ""))
    return "\n".join(lines)
