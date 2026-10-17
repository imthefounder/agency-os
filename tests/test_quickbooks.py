"""QuickBooks: four credentials, masked, and a test that admits what it knows."""
from __future__ import annotations

import unittest

from tests.support import AgencyTestCase
from kernel import quickbooks


class TestQuickBooksCredentials(AgencyTestCase):

    def test_nothing_set_is_not_ready_and_names_what_is_missing(self):
        state = quickbooks.state(self.config)
        self.assertFalse(state["ready"])
        self.assertEqual(sorted(state["missing"]), sorted(quickbooks.ENV_NAMES))
        self.assertIn("QB_CLIENT_ID", state["fields"])

    def test_saving_writes_the_four_names_and_never_returns_them(self):
        out = quickbooks.save(self.config, {"QB_CLIENT_ID": "abc123",
                                            "QB_CLIENT_SECRET": "shhh-secret",
                                            "QB_REALM_ID": "9130345",
                                            "QB_REFRESH_TOKEN": "rt-999"})
        self.assertTrue(out["ok"], out)
        self.assertEqual(sorted(out["written"]), sorted(quickbooks.ENV_NAMES))
        # the reply carries masks, never the values
        blob = repr(out)
        for secret in ("shhh-secret", "rt-999"):
            self.assertNotIn(secret, blob)
        self.assertTrue(out["state"]["ready"])
        self.assertEqual(out["state"]["realm"], "9130345")

    def test_an_unknown_field_is_refused_rather_than_written(self):
        out = quickbooks.save(self.config, {"QB_CLIENT_ID": "abc",
                                            "ANTHROPIC_API_KEY": "sk-should-not-land"})
        self.assertFalse(out["ok"])
        self.assertEqual(out["refused"], ["ANTHROPIC_API_KEY"])
        self.assertFalse(self.config.env("ANTHROPIC_API_KEY"))

    def test_a_dash_clears_a_value(self):
        quickbooks.save(self.config, {"QB_REALM_ID": "9130345"})
        out = quickbooks.save(self.config, {"QB_REALM_ID": "-"})
        self.assertIn("QB_REALM_ID", out["cleared"])
        self.assertFalse(self.config.env("QB_REALM_ID"))

    def test_the_connection_test_refuses_to_claim_anything_offline(self):
        out = quickbooks.test(self.config)
        self.assertFalse(out["ok"])
        self.assertIn(out["reason"], ("offline", "missing"))

    def test_missing_values_are_reported_before_any_network_call(self):
        out = quickbooks.test(self.config)
        self.assertFalse(out["ok"])
        self.assertTrue(out.get("missing") or out.get("reason") == "offline")


if __name__ == "__main__":
    unittest.main()
