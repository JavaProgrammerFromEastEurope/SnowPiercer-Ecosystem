"""Generate an offline trace of v107 requirements, checks and historical gaps."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "AUDIT"
MATRIX = AUDIT / "TRAINOS_V107_CERTIFICATION_MATRIX.json"
REQUIREMENTS = AUDIT / "TRAINOS_V107_REQUIREMENTS.md"
# Keyed by requirement suffix, never by matrix order.
LINKS = {
    "01": ("host probe", "CGROUP-01 ADMISSION-02"),
    "02": ("service lifecycle", "WATCH-01 WATCH-02"),
    "03": ("kernel cleanup", "CGROUP-02 SUP-03"),
    "04": ("pre-exec denial and positive control", "ADMISSION-01 ADMISSION-02"),
    "05": ("peer identity and socket access", "IPC-01 IPC-04"),
    "06": ("persistent replay and permit", "IPC-02 IPC-03"),
    "07": ("legacy write boundary", "LEGACY-01"),
    "08": ("process identity and supervisor regression", "SUP-01 SUP-02 SUP-03"),
    "09": ("watchdog and authority recovery", "WATCH-01 AUTH-01"),
    "10": ("strict verification and warning controls", "WARN-01"),
}
SUPPLEMENT = {
    "08": "tests/domains/ci_release/test_v105_process_identity_and_admission.py",
    "10": "AUDIT/evidence_v107/VERIFICATION_SUMMARY_V107.json",
}


def trace(requirements, matrix):
    checks = {}
    for case in matrix["cases"]:
        key = case["id"]
        if key in checks:
            raise ValueError(f"duplicate check {key}")
        checks[key] = case
    records = {}
    for line in requirements.splitlines():
        if not line.startswith("| TRN107-REQ-"):
            continue
        fields = [s.strip() for s in line.strip("|").split("|")]
        if len(fields) != 5 or not all(fields):
            raise ValueError("invalid requirement row")
        key, description, implementation, historical, gap = fields
        suffix = key.removeprefix("TRN107-REQ-")
        if suffix in records or suffix not in LINKS:
            raise ValueError(f"duplicate or unknown requirement {key}")
        kind, ids = LINKS[suffix]
        linked = []
        for short in ids.split():
            case = checks.get("V107-" + short)
            if not case:
                raise ValueError(f"missing case {short}")
            path = case["evidence"]
            status = case["status"]
            if path is None and status.startswith(("PASS", "FAIL")):
                raise ValueError(f"missing evidence reference {short}")
            if path is not None:
                source = (ROOT / path).resolve()
                if not source.is_relative_to(AUDIT) or not source.is_file():
                    raise ValueError(f"unavailable evidence {path}")
            linked.append({k: case[k] for k in ("id", "status", "evidence", "notes")})
        if suffix in SUPPLEMENT and not (ROOT / SUPPLEMENT[suffix]).is_file():
            raise ValueError(f"missing supplemental source {key}")
        records[suffix] = dict(id=key, requirement=description, implementation=implementation,
                               checkType=kind, historicalClaim=historical, cases=linked,
                               supplementalSource=SUPPLEMENT.get(suffix), outstanding=gap)
    if records.keys() != LINKS.keys():
        raise ValueError("incomplete v107 requirement coverage")
    return {"schema": "trainos.trace.v107.1", "source": "ARCHIVED_V107",
            "decision": "BLOCKED/NO-GO", "operationalReady": False,
            "requirements": [records[k] for k in sorted(records)]}


def report():
    return trace(REQUIREMENTS.read_text(encoding="utf-8"),
                 json.loads(MATRIX.read_text(encoding="utf-8")))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
