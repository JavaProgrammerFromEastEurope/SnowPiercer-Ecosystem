"""Report archived baseline differences against the pinned Git snapshot."""
import json

from .branch_catalog import CONFIG, snapshot, validate_snapshot
from .ops_core import load_json, validate_catalog


def compare(archive, pins):
    validate_catalog(archive)
    validate_snapshot(pins)
    archived = {r["moduleId"]: r["baseline"] for r in archive["modules"]}
    differences = []
    for pin in sorted(pins["modules"], key=lambda r: r["moduleId"]):
        old = archived[pin["moduleId"]]
        # Only the two explanatory labels in the original ECO-001 are aliases.
        if old == "v101 (archived snapshot; not a claim about current release)":
            label = "v101"
        elif old == "SP-OPS v0.1.0 (new offline baseline)":
            label = "SP-OPS v0.1.0"
        else:
            label = old
        if label != pin["baseline"]:
            differences.append({**pin, "archived": old})
    return {"schema": "snowpiercer.branch-comparison.v1",
            "compared": len(archived), "differences": differences,
            "decision": "NO_GO", "operationalReady": False}


if __name__ == "__main__":
    print(json.dumps(compare(load_json(CONFIG / "catalog.json"), snapshot()), indent=2))
