from contextlib import closing
from pathlib import Path
import secrets
import sqlite3
import tempfile
import unittest

from integration_probe import request
from security import AdmissionUnavailable, LocalSimulation


class DecisionLinkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "test.db"
        self.sim = LocalSimulation(self.db, secrets.token_bytes(32))
        self.req = request("trainos-observer", "trainos.telemetry", "read", "link-test")
        self.allowed = self.sim.admit(self.req, simulated_broker_principal="trainos-observer")

    def denied(self, receipt):
        checked = self.sim.verify_decision(self.req, receipt)
        self.assertEqual(checked["decision"], "DENY")
        self.assertIs(checked["executable"], False)
        self.assertIs(checked["operationalReady"], False)
        self.assertNotIn("audit_ref", checked)

    def test_missing_and_invalid_reference(self):
        data = self.allowed.copy()
        del data["audit_ref"]
        self.denied(data)
        for ref in (None, 1, "", "security-sim://audit/" + "a" * 64, self.allowed["audit_ref"] + " "):
            self.denied(dict(data, audit_ref=ref))

    def test_valid_history_and_swapped_reference(self):
        other = request("trainos-observer", "trainos.telemetry", "read", "different")
        rejected = self.sim.admit(other, simulated_broker_principal="unrelated")
        self.assertEqual(self.sim.verify_decision(other, rejected), rejected)
        self.assertEqual(self.sim.verify_decision(self.req, self.allowed), self.allowed)
        self.denied(dict(self.allowed, audit_ref=rejected["audit_ref"]))
        self.denied(rejected)

    def test_substituted_request_and_modified_result(self):
        altered = dict(self.req, action="actuate")
        forged = dict(self.allowed, action="actuate")
        self.assertEqual(self.sim.verify_decision(altered, forged)["decision"], "DENY")
        for change in ({"reason": "other"}, {"extra": True}, {"executable": 0},
                       {"operationalReady": True}, {"authority": "PRODUCTION"}):
            self.denied(dict(self.allowed, **change))

    def test_ignored_insert_cannot_issue_receipt(self):
        with closing(sqlite3.connect(self.db)) as con:
            con.execute("CREATE TRIGGER ignore_entry BEFORE INSERT ON audit_events "
                        "BEGIN SELECT RAISE(IGNORE); END")
        other = request("trainos-observer", "trainos.telemetry", "read", "ignored")
        with self.assertRaisesRegex(AdmissionUnavailable, "AUDIT_WRITE_FAILED"):
            self.sim.admit(other, simulated_broker_principal="trainos-observer")

    def test_damaged_journal_blocks_validation(self):
        with closing(sqlite3.connect(self.db)) as con:
            con.execute("DELETE FROM audit_events")
            con.commit()
        with self.assertRaises(AdmissionUnavailable):
            self.sim.verify_decision(self.req, self.allowed)
