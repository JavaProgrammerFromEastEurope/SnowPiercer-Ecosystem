from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch

from integration_probe import request
from security import AdmissionUnavailable, LocalSimulation, ProductionBlocked


class OperationalStatusTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.sim = LocalSimulation(Path(tmp.name) / "state.db", secrets.token_bytes(32))
        self.req = request("trainos-observer", "trainos.telemetry", "read", "status-test")
        self.allowed = self.sim.admit(self.req, simulated_broker_principal="trainos-observer")

    def check_blocked(self, req, result, simulation, verified):
        out = self.sim.operational_status(req, result)
        self.assertEqual(out["decision"], "NO_GO")
        self.assertIs(out["operationalReady"], False)
        self.assertIs(out["executable"], False)
        self.assertEqual(out["simulationDecision"], simulation)
        self.assertIs(out["auditVerified"], verified)
        self.assertNotIn("audit_ref", out)
        with self.assertRaises(ProductionBlocked):
            self.sim.require_production_admission()

    def test_valid_allow_is_only_a_simulation(self):
        with patch.dict("os.environ", {"OPERATIONAL_READY": "1", "PRODUCTION": "true"}):
            self.check_blocked(self.req, self.allowed, "ALLOW", True)

    def test_audited_denial(self):
        req = request("trainos-observer", "rail.brake", "actuate", "deny-test")
        receipt = self.sim.admit(req, simulated_broker_principal="trainos-observer")
        self.check_blocked(req, receipt, "DENY", True)

    def test_forged_and_incomplete_status(self):
        for receipt in (None, {}, dict(self.allowed, decision="GO"),
                        dict(self.allowed, operationalReady=True),
                        dict(self.allowed, executable=True)):
            self.check_blocked(self.req, receipt, "DENY", False)
        self.check_blocked({}, self.allowed, "DENY", False)

    def test_storage_error(self):
        with patch.object(self.sim, "_verify", side_effect=AdmissionUnavailable("unavailable")):
            self.check_blocked(self.req, self.allowed, "DENY", False)
