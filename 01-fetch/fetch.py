"""Stage 01: fetch the configured issues into <run>/issues/<n>.md via `gh api` (REST only)."""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from config import Config, ConfigError, load_config  # noqa: E402
from frontmatter import dump  # noqa: E402


def gh_api(gh: str, path: str) -> list:
    """Call `gh api --paginate PATH` and return the concatenated JSON arrays."""
    out = subprocess.run([gh, "api", "--paginate", path], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"gh api {path} failed: {out.stderr.strip() or out.stdout.strip()}")
    items, text, i, dec = [], out.stdout, 0, json.JSONDecoder()
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        page, i = dec.raw_decode(text, i)
        items.extend(page if isinstance(page, list) else [page])
    return items


def milestone_number(cfg: Config, gh: str) -> int:
    milestones = gh_api(gh, f"repos/{cfg.repo}/milestones?state=all&per_page=100")
    for m in milestones:
        if m["title"] == cfg.milestone:
            return m["number"]
    titles = ", ".join(m["title"] for m in milestones) or "(none)"
    sys.exit(f"milestone {cfg.milestone!r} not found in {cfg.repo}. Available: {titles}")


def issues_path(cfg: Config, gh: str) -> str:
    path = f"repos/{cfg.repo}/issues?state={cfg.state}&per_page=100"
    if cfg.milestone:
        path += f"&milestone={milestone_number(cfg, gh)}"
    if cfg.labels:
        path += "&labels=" + ",".join(quote(label, safe="") for label in cfg.labels)
    return path


def render(issue: dict, comments: list) -> str:
    meta = {
        "number": issue["number"],
        "title": issue["title"],
        "state": issue["state"],
        "labels": [label["name"] for label in issue.get("labels", [])],
        "milestone": (issue.get("milestone") or {}).get("title", ""),
        "url": issue["html_url"],
    }
    body = f"# {issue['title']}\n\n{(issue.get('body') or '').strip() or '_No description._'}\n\n## Comments\n"
    if not comments:
        body += "\n_No comments._\n"
    for c in comments:
        login = (c.get("user") or {}).get("login", "unknown")
        body += f"\n### {login} · {c['created_at']}\n\n{(c.get('body') or '').strip()}\n"
    return dump(meta, body)


def fetch(cfg: Config, gh: str = "gh") -> list[int]:
    issues = [i for i in gh_api(gh, issues_path(cfg, gh)) if "pull_request" not in i]
    cfg.issues_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        n = issue["number"]
        comments = gh_api(gh, f"repos/{cfg.repo}/issues/{n}/comments?per_page=100")
        (cfg.issues_dir / f"{n}.md").write_text(render(issue, comments))
        written.append(n)
    for old in cfg.issues_dir.glob("*.md"):
        if old.stem.isdigit() and int(old.stem) not in written:
            (cfg.issues_dir / "removed").mkdir(exist_ok=True)
            old.replace(cfg.issues_dir / "removed" / old.name)
    return written


def main(argv: list[str], gh: str = "gh", repo_root=None) -> int:
    cfg_path = Path(argv[argv.index("--config") + 1]) if "--config" in argv else \
        Path(__file__).resolve().parent.parent / "config.md"
    try:
        cfg = load_config(cfg_path, repo_root=repo_root)
    except ConfigError as e:
        sys.exit(f"config error: {e}")
    numbers = fetch(cfg, gh=gh)
    print(f"{len(numbers)} issues -> {cfg.issues_dir}: {', '.join(map(str, numbers)) or '(none)'}")
    if cfg.plans_dir.exists():
        stale = sorted(int(p.stem) for p in cfg.plans_dir.glob("*.md")
                       if p.stem.isdigit() and int(p.stem) not in numbers)
        if stale:
            print(f"stale plans (no matching issue): {', '.join(map(str, stale))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
