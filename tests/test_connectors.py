"""Read-only connectors: mail headers and calendar files, no server needed."""
import os
import pathlib
import sys
import unittest
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENCY_OFFLINE", "1")

from kernel.connectors import (body_snippet, daily_digest, parse_fetch_response,   # noqa: E402
                               parse_ics, parse_when, unfold)

RAW_MAIL = (
    b"From: Megan Holston-Alexander <megan@example.com>\r\n"
    b"To: her@example.com\r\n"
    b"Subject: Re: Monday brief\r\n"
    b"Date: Mon, 12 Oct 2026 09:15:00 -0700\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"\r\n"
    b"Looks good. One change: move the LP section to the top.\r\n"
)

ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
SUMMARY:CLF team sync
DTSTART:20261020T170000Z
DTEND:20261020T173000Z
LOCATION:Zoom
END:VEVENT
BEGIN:VEVENT
SUMMARY:Board dinner, with commas\\, escaped
DTSTART:20261022T010000Z
END:VEVENT
BEGIN:VEVENT
SUMMARY:Last year's offsite
DTSTART:20240101T090000Z
DTEND:20240101T170000Z
END:VEVENT
END:VCALENDAR
"""


class TestMailParsing(unittest.TestCase):
    def test_headers_become_a_readable_row(self):
        rows = parse_fetch_response([(b"1 (FLAGS (\\Seen))", RAW_MAIL)])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["uid"], 1)
        self.assertEqual(row["from"], "Megan Holston-Alexander")
        self.assertEqual(row["address"], "megan@example.com")
        self.assertEqual(row["subject"], "Re: Monday brief")
        self.assertFalse(row["unread"], "\\Seen means it was already read")
        self.assertIn("move the LP section", row["snippet"])

    def test_unread_is_flagged_when_seen_is_absent(self):
        rows = parse_fetch_response([(b"7 (FLAGS ())", RAW_MAIL)])
        self.assertTrue(rows[0]["unread"])

    def test_garbage_entries_are_skipped_not_fatal(self):
        rows = parse_fetch_response([(b"1", None), (b"2", RAW_MAIL)])
        self.assertEqual(len(rows), 1)

    def test_limit_is_respected(self):
        pairs = [(str(i).encode(), RAW_MAIL) for i in range(1, 9)]
        self.assertEqual(len(parse_fetch_response(pairs, limit=3)), 3)

    def test_a_long_body_is_cut_to_a_snippet(self):
        self.assertLessEqual(len(body_snippet(
            __import__("email").message_from_bytes(RAW_MAIL), limit=20)), 20)


class TestCalendarParsing(unittest.TestCase):
    def test_upcoming_events_come_back_in_order(self):
        now = datetime(2026, 10, 15, tzinfo=timezone.utc)
        events = parse_ics(ICS, now=now)
        self.assertEqual([e["title"] for e in events],
                         ["CLF team sync", "Board dinner, with commas, escaped"])

    def test_past_events_are_left_out(self):
        now = datetime(2026, 10, 15, tzinfo=timezone.utc)
        titles = [e["title"] for e in parse_ics(ICS, now=now)]
        self.assertNotIn("Last year's offsite", titles)

    def test_details_are_kept(self):
        now = datetime(2026, 10, 15, tzinfo=timezone.utc)
        first = parse_ics(ICS, now=now)[0]
        self.assertEqual(first["location"], "Zoom")
        self.assertEqual(first["start"].hour, 17)
        self.assertEqual(first["end"].minute, 30)

    def test_wrapped_lines_are_unfolded(self):
        self.assertEqual(unfold("SUMMARY:one\r\n two"), "SUMMARY:onetwo")

    def test_bad_dates_are_dropped_not_guessed(self):
        self.assertIsNone(parse_when("not-a-date"))
        self.assertIsNone(parse_when(""))
        self.assertEqual(parse_when("20261020T170000Z").year, 2026)

    def test_an_empty_calendar_is_empty(self):
        self.assertEqual(parse_ics("", now=datetime.now(timezone.utc)), [])


class TestDigest(unittest.TestCase):
    def test_digest_names_the_unread_and_the_next_meeting(self):
        now = datetime(2026, 10, 15, tzinfo=timezone.utc)
        mail = parse_fetch_response([(b"1 (FLAGS ())", RAW_MAIL)])
        events = parse_ics(ICS, now=now)
        text = daily_digest(mail, events)
        self.assertIn("1 unread", text)
        self.assertIn("Megan Holston-Alexander", text)
        self.assertIn("CLF team sync", text)

    def test_digest_is_honest_when_nothing_could_be_read(self):
        text = daily_digest([], [])
        self.assertIn("No mail read", text)
        self.assertNotIn("unread", text)
