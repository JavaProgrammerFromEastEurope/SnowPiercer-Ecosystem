import unittest
from unittest.mock import patch

from scripts.ci import isolation_report_v107 as probe


class IsolationTest(unittest.TestCase):
    def test_exact_mount_type_and_path(self):
        line = "1 0 0:1 / /sys/fs/cgroup ro - cgroup2 cgroup rw"
        self.assertTrue(probe.cgroup2_mount(line))
        for bad in ("", " - ", line.replace("cgroup2", "cgroup"),
                    line.replace("/sys/fs/cgroup", "/tmp/sys/fs/cgroup")):
            self.assertFalse(probe.cgroup2_mount(bad))

    def test_missing_mount_does_not_inherit_historical_observation(self):
        with patch.object(probe, "observe_host", return_value={"visibility": "NOT_VISIBLE"}):
            result = probe.isolation_report("PASS")
        self.assertIs(result["archive"]["mount"], True)
        self.assertEqual(result["host"]["visibility"], "NOT_VISIBLE")
        self.assertEqual(result["isolation"], "BLOCKED")

    def test_visibility_and_green_model_cannot_certify_kernel(self):
        host = {"visibility": "VISIBLE", "controllersFile": True, "authorityDirectory": True}
        with patch.object(probe, "observe_host", return_value=host):
            for value in ("PASS", "FAIL", "NOT_RUN"):
                result = probe.isolation_report(value)
                self.assertEqual(result["model"]["result"], value)
                self.assertEqual(result["isolation"], "BLOCKED")
                self.assertEqual(result["decision"], "NO_GO")
                self.assertIs(result["operationalReady"], False)

    def test_unavailable_proc(self):
        with patch.object(probe.Path, "read_text", side_effect=PermissionError):
            self.assertEqual(probe.observe_host()["visibility"], "UNKNOWN")

    def test_no_override_value(self):
        with self.assertRaises(ValueError):
            probe.isolation_report("GO")
