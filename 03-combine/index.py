"""Stage 03 helper: read every plan's front matter and print groups, collisions and order as JSON.

  python3 03-combine/index.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from config import Config, ConfigError, load_config  # noqa: E402
from frontmatter import parse  # noqa: E402

NEW = " (new)"


def _files(p: dict) -> set[str]:
    out = set()
    for f in p.get("files") or []:
        f = str(f)
        out.add(f[: -len(NEW)] if f.endswith(NEW) else f)
    return out


def _sccs(nodes: set[int], edges: dict[int, set[int]]) -> list[list[int]]:
    """Tarjan's strongly connected components over `nodes` (edges: dep -> dependents)."""
    index, low, stack, on, out, counter = {}, {}, [], set(), [], [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in edges.get(v, ()):
            if w not in nodes:
                continue
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            out.append(sorted(comp))

    for v in sorted(nodes):
        if v not in index:
            visit(v)
    return out


def _split_by_collisions(layer: list[int], files: dict[int, set[str]]) -> list[list[int]]:
    phases: list[list[int]] = []
    for n in sorted(layer):
        for ph in phases:
            if not any(files[n] & files[m] for m in ph):
                ph.append(n)
                break
        else:
            phases.append([n])
    return phases


def build_index(plans: list[dict]) -> dict:
    by_issue = {int(p["issue"]): p for p in plans}
    nums = set(by_issue)

    groups: dict[str, list[int]] = {}
    cross: dict[str, list[int]] = {}
    for n in sorted(nums):
        domains = [str(d) for d in by_issue[n].get("domains") or ["(none)"]]
        groups.setdefault(domains[0], []).append(n)
        for d in domains[1:]:
            cross.setdefault(d, []).append(n)

    files = {n: _files(by_issue[n]) for n in nums}
    owners: dict[str, list[int]] = {}
    for n in sorted(nums):
        for f in files[n]:
            owners.setdefault(f, []).append(n)
    collisions = {f: ns for f, ns in sorted(owners.items()) if len(ns) > 1}

    deps = {n: {int(d) for d in by_issue[n].get("depends_on") or []} for n in nums}
    external = {str(n): sorted(deps[n] - nums) for n in sorted(nums) if deps[n] - nums}
    internal = {n: deps[n] & nums for n in nums}
    dependents: dict[int, set[int]] = {}
    for n, ds in internal.items():
        for d in ds:
            dependents.setdefault(d, set()).add(n)

    remaining, done, order, cycles, released = set(nums), set(), [], [], set()
    while remaining:
        ready = [n for n in remaining
                 if not internal[n] - done - (_cycle_of(n, cycles) if n in released else set())]
        if not ready:
            stuck = [c for c in _sccs(remaining, dependents)
                     if len(c) > 1 or c[0] in internal[c[0]]]
            # Release the lowest-numbered member of a cycle that nothing outside it still blocks.
            for comp in stuck:
                if not set().union(*(internal[m] for m in comp)) - set(comp) - done:
                    if comp not in cycles:
                        cycles.append(comp)
                    released.add(comp[0])
                    break
            else:
                raise RuntimeError(f"cannot order issues: {sorted(remaining)}")
            continue
        order.extend(_split_by_collisions(ready, files))
        done |= set(ready)
        remaining -= set(ready)

    phase = {n: i + 1 for i, ph in enumerate(order) for n in ph}
    return {
        "groups": groups,
        "cross": cross,
        "collisions": collisions,
        "order": order,
        "cycles": sorted(cycles),
        "external": external,
        "manual": sorted(n for n in nums if by_issue[n].get("kind") == "manual"),
        "plans": {str(n): {"title": by_issue[n].get("title", ""),
                           "domains": by_issue[n].get("domains") or [],
                           "kind": by_issue[n].get("kind", ""),
                           "size": by_issue[n].get("size", ""),
                           "phase": phase[n]} for n in sorted(nums)},
    }


def _cycle_of(n: int, cycles: list[list[int]]) -> set[int]:
    for c in cycles:
        if n in c:
            return set(c)
    return set()


def index_run(cfg: Config) -> dict:
    issues = {int(p.stem) for p in cfg.issues_dir.glob("*.md") if p.stem.isdigit()} \
        if cfg.issues_dir.exists() else set()
    plans, stale = [], []
    for p in sorted(cfg.plans_dir.glob("*.md")) if cfg.plans_dir.exists() else []:
        if not p.stem.isdigit():
            continue
        if int(p.stem) not in issues:
            stale.append(int(p.stem))
            continue
        meta, _ = parse(p.read_text())
        meta.setdefault("issue", int(p.stem))
        plans.append(meta)
    out = build_index(plans)
    out["stale"] = sorted(stale)
    out["unplanned"] = sorted(issues - {int(p["issue"]) for p in plans})
    return out


def main() -> int:
    try:
        cfg = load_config(Path(__file__).resolve().parent.parent / "config.md")
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(index_run(cfg), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
