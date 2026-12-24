#!/usr/bin/env python3
"""Antigravity lifecycle hook and CLI scanner for ADR-worthy commits.

Scans commits since the last reviewed SHA (stored in `.git/adr-last-scanned`)
and flags only commits that match architectural-change heuristics and have not
already updated an ADR under `docs/ADR-*.md`.

Modes:
- Hook mode (default, stdin JSON): handles Antigravity `SessionStart` and
  `Stop` hook events using strict camelCase protojson payloads.
- CLI mode:
  - `--scan`: print a human-readable scan report for unscanned commits.
  - `--mark-reviewed [REV]`: record `REV` (default `HEAD`) as reviewed.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

STATE_FILENAME = "adr-last-scanned"
ADR_FILE_RE = re.compile(r"^docs/ADR-\d{4}-.*\.md$")

# Deterministic path patterns indicating potential architectural significance.
ARCHITECTURAL_PATH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "container/deployment definition",
        re.compile(r"(^|/)Dockerfile(\..*)?$|(^|/)(docker-)?compose.*\.ya?ml$"),
    ),
    (
        "dependency/build configuration",
        re.compile(r"^(pyproject\.toml|requirements.*\.txt|setup\.(py|cfg))$"),
    ),
    (
        "CI/CD workflow",
        re.compile(r"^\.github/workflows/.*\.ya?ml$"),
    ),
    (
        "deployment/runtime script",
        re.compile(r"^scripts\s*/.*"),
    ),
    (
        "agent/harness configuration",
        re.compile(r"^(AGENTS\.md|\.agents/hooks\.json)$"),
    ),
]

LARGE_DIFF_FILE_THRESHOLD = 5
LARGE_DIFF_ADDED_LINES_THRESHOLD = 150


@dataclass
class ScanReport:
    head_sha: str
    commits: list[str]
    has_adr_update: bool
    signals: list[str]
    changed_files: list[str]

    @property
    def needs_review(self) -> bool:
        return bool(self.commits) and not self.has_adr_update and bool(self.signals)


def _run_git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def _resolve_repo_root(start_dir: Path) -> Path | None:
    top = _run_git(start_dir, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def _state_file(repo_root: Path) -> Path:
    git_dir_raw = _run_git(repo_root, "rev-parse", "--git-dir")
    git_dir = Path(git_dir_raw)
    if not git_dir.is_absolute():
        git_dir = repo_root / git_dir
    return git_dir / STATE_FILENAME


def _read_last_scanned(repo_root: Path) -> str | None:
    path = _state_file(repo_root)
    if not path.is_file():
        return None
    sha = path.read_text(encoding="utf-8").strip()
    if not sha:
        return None
    # Verify the recorded commit still exists in this repo (e.g. after rebase).
    proc = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return sha


def _write_last_scanned(repo_root: Path, sha: str) -> None:
    path = _state_file(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{sha}\n", encoding="utf-8")


def _commit_range(repo_root: Path, last_sha: str | None) -> tuple[str, list[str]]:
    head_sha = _run_git(repo_root, "rev-parse", "HEAD")
    if not head_sha:
        return "", []
    if last_sha == head_sha:
        return head_sha, []

    if last_sha:
        rev_range = f"{last_sha}..{head_sha}"
        raw_commits = _run_git(repo_root, "log", "--oneline", rev_range)
        commits = [line for line in raw_commits.splitlines() if line.strip()]
        if commits:
            return head_sha, commits

    # Fallback: inspect only HEAD when no prior state exists or history diverged.
    raw_head = _run_git(repo_root, "log", "-n", "1", "--oneline", head_sha)
    return head_sha, [raw_head] if raw_head else []


def _collect_diff_details(
    repo_root: Path, last_sha: str | None, head_sha: str
) -> tuple[list[tuple[str, str]], int]:
    if last_sha and last_sha != head_sha:
        # Check if last_sha is an ancestor of head_sha.
        anc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", last_sha, head_sha],
            cwd=repo_root,
            capture_output=True,
            check=False,
        )
        diff_args = (
            [f"{last_sha}..{head_sha}"]
            if anc.returncode == 0
            else [f"{head_sha}~1", head_sha]
        )
    else:
        has_parent = subprocess.run(
            ["git", "rev-parse", "--verify", f"{head_sha}~1"],
            cwd=repo_root,
            capture_output=True,
            check=False,
        )
        diff_args = (
            [f"{head_sha}~1", head_sha]
            if has_parent.returncode == 0
            else ["--root", head_sha]
        )

    name_status_raw = _run_git(repo_root, "diff", "--name-status", *diff_args)
    entries: list[tuple[str, str]] = []
    for line in name_status_raw.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            entries.append((parts[0], parts[-1]))

    numstat_raw = _run_git(repo_root, "diff", "--numstat", *diff_args)
    added_non_doc = 0
    for line in numstat_raw.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added_str, _, filepath = parts
        if filepath.startswith(("docs/", "tests/")) or not added_str.isdigit():
            continue
        added_non_doc += int(added_str)

    return entries, added_non_doc


def scan_repository(repo_root: Path) -> ScanReport:
    last_sha = _read_last_scanned(repo_root)
    head_sha, commits = _commit_range(repo_root, last_sha)
    if not commits:
        return ScanReport(
            head_sha=head_sha,
            commits=[],
            has_adr_update=False,
            signals=[],
            changed_files=[],
        )

    entries, added_non_doc = _collect_diff_details(repo_root, last_sha, head_sha)
    changed_files = [path for _, path in entries]
    has_adr_update = any(ADR_FILE_RE.match(path) for path in changed_files)

    signals: list[str] = []
    seen_signals: set[str] = set()

    def _add_signal(label: str) -> None:
        if label not in seen_signals:
            seen_signals.add(label)
            signals.append(label)

    for status, path in entries:
        for label, pattern in ARCHITECTURAL_PATH_PATTERNS:
            if pattern.search(path):
                _add_signal(f"{label} ({path})")
        if (
            status.startswith("A")
            and path.startswith("sv_deploy/")
            and path.endswith(".py")
        ):
            _add_signal(f"new Python module ({path})")

    non_doc_files = [
        path for path in changed_files if not path.startswith(("docs/", "tests/"))
    ]
    if len(non_doc_files) >= LARGE_DIFF_FILE_THRESHOLD:
        _add_signal(f"multi-file code change ({len(non_doc_files)} files)")
    if added_non_doc >= LARGE_DIFF_ADDED_LINES_THRESHOLD:
        _add_signal(f"substantial code addition (+{added_non_doc} lines)")

    return ScanReport(
        head_sha=head_sha,
        commits=commits,
        has_adr_update=has_adr_update,
        signals=signals,
        changed_files=changed_files,
    )


def _format_review_prompt(report: ScanReport) -> str:
    commit_list = "; ".join(report.commits[:5])
    if len(report.commits) > 5:
        commit_list += f"; ... (+{len(report.commits) - 5} more)"
    signal_list = ", ".join(report.signals[:6])
    return (
        f"ADR check: unscanned commit(s) [{commit_list}] matched architectural "
        f"signals [{signal_list}] with no ADR update in `docs/`. "
        "Use the `adr-review` skill to inspect the diff. If a meaningful "
        "architectural decision occurred, draft a `Proposed` ADR in `docs/` and "
        "update `docs/README.md` for human review. Once handled (or if no ADR "
        "is warranted), mark the commit reviewed with: "
        "`python3 .agents/hooks/adr_commit_check.py --mark-reviewed`."
    )


def _handle_hook_event(payload: dict[str, object]) -> dict[str, object]:
    event = str(payload.get("hookEventName", ""))
    cwd_raw = payload.get("cwd")
    workspace_paths = payload.get("workspacePaths")

    start_dir: Path | None = None
    if isinstance(cwd_raw, str) and cwd_raw:
        start_dir = Path(cwd_raw)
    elif isinstance(workspace_paths, list) and workspace_paths:
        first = workspace_paths[0]
        if isinstance(first, str) and first:
            start_dir = Path(first)
    if start_dir is None:
        start_dir = Path.cwd()

    repo_root = _resolve_repo_root(start_dir)
    if repo_root is None:
        return {}

    if event == "Stop":
        if payload.get("continuationActive"):
            return {}
        if payload.get("terminationReason") != "NO_TOOL_CALL":
            return {}

        report = scan_repository(repo_root)
        if not report.commits:
            return {}
        if not report.needs_review:
            _write_last_scanned(repo_root, report.head_sha)
            return {}
        return {
            "decision": "continue",
            "reason": _format_review_prompt(report),
        }

    if event == "SessionStart":
        report = scan_repository(repo_root)
        if not report.commits:
            return {}
        if not report.needs_review:
            _write_last_scanned(repo_root, report.head_sha)
            return {}
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": _format_review_prompt(report),
                    }
                }
            ]
        }

    return {}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan git commits for ADR-worthy architectural changes."
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="Run a CLI scan of unscanned commits and print the report.",
    )
    parser.add_argument(
        "--mark-reviewed",
        nargs="?",
        const="HEAD",
        metavar="REV",
        help="Mark REV (default: HEAD) as reviewed in .git/adr-last-scanned.",
    )
    args = parser.parse_args()

    if args.mark_reviewed is not None:
        repo_root = _resolve_repo_root(Path.cwd())
        if repo_root is None:
            print("Not inside a git repository.", file=sys.stderr)
            return 1
        sha = _run_git(repo_root, "rev-parse", args.mark_reviewed)
        if not sha:
            print(f"Could not resolve revision: {args.mark_reviewed}", file=sys.stderr)
            return 1
        _write_last_scanned(repo_root, sha)
        print(f"Marked {sha[:7]} as ADR-reviewed.")
        return 0

    if args.scan:
        repo_root = _resolve_repo_root(Path.cwd())
        if repo_root is None:
            print("Not inside a git repository.", file=sys.stderr)
            return 1
        report = scan_repository(repo_root)
        print(f"HEAD: {report.head_sha[:7] if report.head_sha else 'none'}")
        print(f"Unscanned commits: {len(report.commits)}")
        for commit in report.commits:
            print(f"  - {commit}")
        print(f"ADR updated in range: {report.has_adr_update}")
        print(f"Architectural signals: {len(report.signals)}")
        for signal in report.signals:
            print(f"  - {signal}")
        print(f"Needs ADR review: {report.needs_review}")
        return 0

    # Hook mode: read camelCase protojson from stdin and emit JSON on stdout.
    raw_input = sys.stdin.read().strip()
    if not raw_input:
        print("{}")
        return 0
    try:
        payload = json.loads(raw_input)
    except json.JSONDecodeError:
        print("{}")
        return 0

    if not isinstance(payload, dict):
        print("{}")
        return 0

    response = _handle_hook_event(payload)
    print(json.dumps(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
