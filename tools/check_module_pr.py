"""Read-only comparison of module/* with an already fetched integration branch."""
import argparse
import subprocess
import sys

BASE = "SnowPiercer-Development-Orchestrator"
PATHS = {
    "module/trainos": "trainos/",
    "module/integration-operations": "subsystems/operations/",
    **{"module/" + name: "subsystems/" + name + "/" for name in
       ("ai-cognition", "energy", "island", "life-support", "logistics",
        "rail-system", "security")},
}


def git(*args):
    return subprocess.check_output(["git", *args])


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def check(branch, base, head):
    prefix = PATHS[branch]
    base, head = commit(base), commit(head)
    common = git("merge-base", "--all", base, head).decode().splitlines()
    if len(common) != 1:
        raise ValueError("ambiguous merge base")
    changed = git("diff", "--no-renames", "--name-only", "-z", common[0], head)
    paths = [p for p in changed.split(b"\0") if p]
    outside = [p for p in paths if not p.startswith(prefix.encode())]
    if outside:
        raise ValueError(f"{len(outside)} paths outside {prefix}, e.g. {outside[:3]!r}")
    # Uses the real three-way merge engine without touching the working tree.
    git("merge-tree", "--write-tree", "--no-messages", base, head)
    status = "clean" if paths else "no changes to propose"
    print(f"{branch}: {status}, {len(paths)} paths, base {base[:12]}, head {head[:12]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branch", choices=sorted(PATHS))
    parser.add_argument("--base", default="origin/" + BASE)
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()
    try:
        check(args.branch, args.base, args.head)
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"Compare failed for {args.branch}: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.output:
            print(error.output.decode(errors="replace")[:2000], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
