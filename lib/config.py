"""Load and validate the workspace's config.md."""
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from frontmatter import parse

STATES = ("open", "closed", "all")


class ConfigError(Exception):
    pass


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def _as_list(v) -> list[str]:
    if v in ("", None):
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [s.strip() for s in str(v).split(",") if s.strip()]


def git_root(start: Path) -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start,
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise ConfigError(f"not inside a git repository: {start}")
    return Path(out.stdout.strip())


@dataclass
class Config:
    repo: str
    milestone: str
    labels: list
    state: str
    run_name: str
    output_dir: Path
    domain_source: str
    project_rules: list
    repo_root: Path

    @property
    def run_dir(self) -> Path:
        return self.output_dir / self.run_name

    @property
    def issues_dir(self) -> Path:
        return self.run_dir / "issues"

    @property
    def plans_dir(self) -> Path:
        return self.run_dir / "plans"

    @property
    def combined_path(self) -> Path:
        return self.run_dir / "implementation-plan.md"


def load_config(path: Path, repo_root: Path | None = None) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"config not found: {path}")
    meta, _ = parse(path.read_text())

    repo = str(meta.get("repo", "")).strip()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ConfigError(f"repo must be owner/name, got {repo!r}")
    milestone = str(meta.get("milestone", "") or "").strip()
    labels = _as_list(meta.get("labels"))
    if not milestone and not labels:
        raise ConfigError("set a milestone or labels; refusing to fetch every issue in the repo")
    state = str(meta.get("state", "open") or "open").strip()
    if state not in STATES:
        raise ConfigError(f"state must be one of {', '.join(STATES)}, got {state!r}")
    run_name = slug(meta.get("run_name") or milestone or "-".join(labels))
    if not run_name:
        raise ConfigError("run_name is empty after removing punctuation; set run_name to letters or digits")
    out = str(meta.get("output_dir") or "issue-runs").strip()
    root = Path(repo_root) if repo_root else git_root(path.resolve().parent)

    return Config(
        repo=repo,
        milestone=milestone,
        labels=labels,
        state=state,
        run_name=run_name,
        output_dir=root / out,
        domain_source=str(meta.get("domain_source") or "labels").strip(),
        project_rules=_as_list(meta.get("project_rules")) or ["AGENTS.md", "CLAUDE.md"],
        repo_root=root,
    )


def main(argv: list[str]) -> int:
    import sys
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "config.md"
    try:
        cfg = load_config(path)
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 1
    scope = " + ".join(filter(None, [cfg.milestone and f"milestone {cfg.milestone}",
                                      cfg.labels and f"labels {','.join(cfg.labels)}"]))
    print(f"ok: {cfg.repo}, {scope}, state {cfg.state} -> {cfg.run_dir}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv))
