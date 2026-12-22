"""Stage 02 helper: validate plan front matter, and list issues that have no plan yet.

  python3 02-plan/lint_plan.py todo            unplanned issue numbers, one per line
  python3 02-plan/lint_plan.py check [paths]   validate plans (default: every plan in the run)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from config import Config, ConfigError, load_config  # noqa: E402
from frontmatter import parse  # noqa: E402

KEYS = ("issue", "title", "domains", "files", "depends_on", "kind", "size")
NEW = " (new)"


def lint(plan_path: Path, repo_root: Path) -> list[str]:
    meta, _ = parse(Path(plan_path).read_text())
    if not meta:
        return ["no front matter"]
    errors = [f"missing key: {k}" for k in KEYS if k not in meta]

    issue = meta.get("issue")
    if "issue" in meta:
        if not isinstance(issue, int):
            errors.append(f"issue must be a number, got {issue!r}")
        elif Path(plan_path).stem != str(issue):
            errors.append(f"issue {issue} does not match file name {Path(plan_path).name}")

    kind = meta.get("kind")
    if "kind" in meta and kind not in ("code", "manual"):
        errors.append(f"kind must be code or manual, got {kind!r}")
    if "size" in meta and meta["size"] not in ("S", "M", "L"):
        errors.append(f"size must be S, M or L, got {meta['size']!r}")

    domains = meta.get("domains")
    if "domains" in meta and (not isinstance(domains, list) or not domains):
        errors.append("domains must list at least one domain")

    deps = meta.get("depends_on", [])
    if "depends_on" in meta and not isinstance(deps, list):
        errors.append("depends_on must be a list like [3, 4]")
    elif "depends_on" in meta:
        for d in deps:
            if not isinstance(d, int):
                errors.append(f"depends_on must list issue numbers, got {d!r}")

    files = meta.get("files", [])
    if "files" in meta and not isinstance(files, list):
        errors.append("files must be a list like [path/a, path/b]")
    elif "files" in meta:
        if kind == "code" and not files:
            errors.append("a code plan must list files")
        for f in files:
            f = str(f)
            if f.endswith(NEW):
                continue
            if not (Path(repo_root) / f).exists():
                errors.append(f"file not found (mark new files ' (new)'): {f}")
    return errors


def resolve(arg: str, repo_root: Path, cwd: Path | None = None) -> Path:
    """A plan path as given: absolute, relative to the current folder, or relative to the repo root."""
    p = Path(arg)
    if p.is_absolute():
        return p
    here = Path(cwd or Path.cwd()) / p
    return here.resolve() if here.exists() else (Path(repo_root) / p).resolve()


def unplanned(cfg: Config) -> list[int]:
    if not cfg.issues_dir.exists():
        return []
    issues = {int(p.stem) for p in cfg.issues_dir.glob("*.md") if p.stem.isdigit()}
    planned = {int(p.stem) for p in cfg.plans_dir.glob("*.md") if p.stem.isdigit()} \
        if cfg.plans_dir.exists() else set()
    return sorted(issues - planned)


def main(argv: list[str]) -> int:
    try:
        cfg = load_config(Path(__file__).resolve().parent.parent / "config.md")
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 1
    cmd = argv[1] if len(argv) > 1 else "todo"
    if cmd == "todo":
        for n in unplanned(cfg):
            print(n)
        return 0
    if cmd == "check":
        paths = [resolve(p, cfg.repo_root) for p in argv[2:]] or sorted(cfg.plans_dir.glob("*.md"))
        bad = 0
        for p in paths:
            errs = lint(p, cfg.repo_root)
            bad += bool(errs)
            for e in errs:
                print(f"{p.name}: {e}")
        print(f"{len(paths) - bad}/{len(paths)} plans valid")
        return 1 if bad else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
