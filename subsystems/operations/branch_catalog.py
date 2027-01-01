"""Offline Git snapshot for the roadmap. The archived OPS inventory stays intact."""
import json
from pathlib import Path
import re

from .ops_core import InventoryError, MODULE_IDS, load_json

CONFIG = Path(__file__).parent / "config"
BRANCHES = {
    "SP-SW": "module/trainos", "SP-RAIL": "module/rail-system",
    "SP-ENERGY": "module/energy", "SP-LIFE": "module/life-support",
    "SP-LOG": "module/logistics", "SP-SAFE": "module/security",
    "SP-AI": "module/ai-cognition", "SP-ISLAND": "module/island",
    "SP-OPS": "module/integration-operations",
}


def validate_snapshot(data):
    if not isinstance(data, dict) or data.get("schema") != "snowpiercer.branch-catalog.v1":
        raise InventoryError("Unknown branch catalog")
    records = data.get("modules")
    if not isinstance(records, list) or len(records) != len(MODULE_IDS):
        raise InventoryError("Expected nine module pins")
    seen = set()
    for row in records:
        if not isinstance(row, dict) or set(row) != {"moduleId", "branch", "sha", "baseline"}:
            raise InventoryError("Invalid pin fields")
        if any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise InventoryError("Pin fields must be nonempty strings")
        key = row["moduleId"]
        if key in seen or key not in MODULE_IDS or BRANCHES[key] != row["branch"]:
            raise InventoryError("Duplicate or mismatched module branch")
        if not re.fullmatch("[0-9a-f]{40}", row["sha"]) or row["sha"] == "0" * 40:
            raise InventoryError("Expected a complete Git commit ID")
        seen.add(key)


def snapshot():
    data = load_json(CONFIG / "branches-2027-01-01.json")
    validate_snapshot(data)
    return data


if __name__ == "__main__":
    print(json.dumps(snapshot(), indent=2))
