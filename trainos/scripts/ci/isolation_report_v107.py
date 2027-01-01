"""Read-only cgroup observation. No provision, attach, kill or authorization."""
import json
from pathlib import Path

from .trace_v107 import AUDIT


def cgroup2_mount(mountinfo):
    for line in mountinfo.splitlines():
        pre, sep, post = line.partition(" - ")
        fields = pre.split()
        if (sep and len(fields) >= 6 and fields[4] == "/sys/fs/cgroup"
                and post.split()[:1] == ["cgroup2"]):
            return True
    return False


def observe_host():
    mount = Path("/sys/fs/cgroup")
    try:
        info = Path("/proc/self/mountinfo").read_text(encoding="utf-8")
        mounted = cgroup2_mount(info)
        controllers = (mount / "cgroup.controllers").is_file() if mounted else False
        subtree = mount / "trainos-authority"
        delegated_path = mounted and not subtree.is_symlink() and subtree.is_dir()
    except (OSError, UnicodeError):
        return {"source": "LIVE_READ_ONLY", "visibility": "UNKNOWN"}
    return {"source": "LIVE_READ_ONLY", "visibility": "VISIBLE" if mounted else "NOT_VISIBLE",
            "controllersFile": controllers, "authorityDirectory": delegated_path}


def isolation_report(model_result="NOT_RUN"):
    if model_result not in ("PASS", "FAIL", "NOT_RUN"):
        raise ValueError("invalid model result")
    path = AUDIT / "evidence_v107/CGROUP_HOST_PROBE_V107.json"
    archived = json.loads(path.read_text(encoding="utf-8"))
    if archived.get("schema") != "trainos.v107.real-host-containment-probe":
        raise ValueError("unexpected archived probe schema")
    return {
        "schema": "trainos.isolation-observation.v107.1",
        "model": {"source": "CALLER_REPORTED_SIMULATION", "result": model_result},
        "archive": {"source": "ARCHIVED_V107", "probe": path.name,
                    "mount": archived["cgroup2_mount"], "errors": archived["errors"]},
        "host": observe_host(),
        "unverified": ["delegation", "kernel attach", "orphan cleanup", "manager restart"],
        "isolation": "BLOCKED", "decision": "NO_GO", "operationalReady": False,
    }


if __name__ == "__main__":
    print(json.dumps(isolation_report(), indent=2))
