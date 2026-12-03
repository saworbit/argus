#!/usr/bin/env python3
"""Check a pull request against the rules in AGENTS.md that CI can see.

The `pull requests` workflow runs each check as a job of its own:

- `changelog entry`: a change outside the tests adds a file under
  `changelog.d/` or changes `CHANGELOG.md`. A pull request labelled
  `no-changelog` needs no entry, and neither does a Dependabot update.
  `argus_ci.py changelog` checks the form of each fragment.
- `pull request text`: the title, the body and every commit message read
  as the maintainer wrote them. No en or em dash, no co-author trailer, no
  generated-by line and no tool or model name. The squash merge takes the
  title and the commit messages, so they land on `main`. Lines inside
  fenced code blocks are quoted output and are checked for trailers only.

Run it before you push, from the repository root:

  python tools/argus_pr.py
  python tools/argus_pr.py --title "..." --body-file pr.md

Locally it compares HEAD with origin/main through git. CI passes the
changed files and the commits it read from the compare API instead,
because a full fetch of this repository costs more than the job.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NO_CHANGELOG = "no-changelog"
CHANGELOG = "CHANGELOG.md"
FRAGMENTS = "changelog.d/"
DEPENDABOT_PREFIX = "dependabot/"
# A long report helps nobody. The first problems show what to fix.
MAX_TEXT_PROBLEMS = 10

# Test suites, their fixtures and recorded test data change no behaviour
# an operator can see, so they need no changelog entry.
TEST_PATH = re.compile(
    r"^tools/(?:test_[^/]*\.py$|testdata/|fixtures/|argus_mcp/(?:tests|testdata|fuzz)/)")

# The compare API spells the status as a word, git as a letter.
_STATUS = {"added": "A", "removed": "D", "modified": "M", "renamed": "R",
           "copied": "C", "changed": "M", "unchanged": "M"}

_COAUTHOR = re.compile(r"(?i)^\s*co-authored-by\s*:")
_GENERATED = re.compile(r"(?i)\bgenerated (with|by)\b")
_TOOL = re.compile(r"\b(Claude|Anthropic|ChatGPT|OpenAI|Codex|Copilot|Gemini|Grok)\b")
_DASHES = (chr(0x2013), chr(0x2014))  # the en dash and the em dash


def parse_changes(text):
    """[(status letter, (path, ...))] from `git diff --name-status` lines.

    A rename or a copy lists the old path and then the new one.
    """
    changes = []
    for line in text.splitlines():
        parts = [part.strip() for part in line.split("\t") if part.strip()]
        if len(parts) < 2:
            continue
        status = _STATUS.get(parts[0].lower(), parts[0][:1].upper())
        changes.append((status, tuple(parts[1:])))
    return changes


def needs_entry(path):
    """Whether a change to the path needs a changelog entry."""
    if path == CHANGELOG or path.startswith(FRAGMENTS):
        return False
    return not TEST_PATH.match(path)


def is_entry(status, paths):
    """Whether a change records a changelog entry."""
    if status == "D":
        return False
    path = paths[-1]
    if path == CHANGELOG:
        return True
    return path.startswith(FRAGMENTS) and path != FRAGMENTS + ".gitkeep"


def changelog_problems(changes, labels, head_ref):
    """The changelog rule for one branch."""
    if NO_CHANGELOG in labels or head_ref.startswith(DEPENDABOT_PREFIX):
        return []
    if any(is_entry(status, paths) for status, paths in changes):
        return []
    code = next((path for _, paths in changes for path in paths
                 if needs_entry(path)), None)
    if code is None:
        return []
    return [f"{code} changes, but there is no changelog entry. Add a file "
            f"under {FRAGMENTS} as CONTRIBUTING.md says. If no one can "
            f"notice the change, label the pull request {NO_CHANGELOG} instead."]


def text_problems(where, text):
    """The writing rules for one piece of text: a title, a body or a commit message."""
    problems = []
    fenced = False
    lines = text.replace("\r\n", "\n").split("\n")
    for number, line in enumerate(lines, 1):
        place = where if len(lines) == 1 else f"{where} line {number}"
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if _COAUTHOR.match(line):
            problems.append(f"{place}: remove the co-author trailer.")
        if _GENERATED.search(line):
            problems.append(f"{place}: remove the generated-by line.")
        if fenced:
            continue
        if any(dash in line for dash in _DASHES):
            problems.append(f"{place}: replace the dash with a full stop or a comma.")
        tool = _TOOL.search(line)
        if tool:
            problems.append(f'{place}: remove "{tool[0]}". Describe the change, not the tool.')
    return problems


def pull_request_text_problems(title, body, commits, head_ref):
    """The writing rules for a pull request's title, body and commit messages.

    A Dependabot update keeps its own title and body. Its commit messages
    are still checked, because they are what the squash merge keeps.
    """
    problems = []
    if not head_ref.startswith(DEPENDABOT_PREFIX):
        if title is not None:
            problems += text_problems("title", title)
        if body is not None:
            problems += text_problems("body", body)
    for sha, message in commits:
        problems += text_problems(f"commit {sha}", message.strip("\n"))
    return problems[:MAX_TEXT_PROBLEMS]


def parse_commits(text):
    """[(short sha, message)] from records of sha, U+001F, message, U+001E."""
    commits = []
    for record in text.split("\x1e"):
        record = record.strip("\n")
        if record:
            sha, _, message = record.partition("\x1f")
            commits.append((sha, message))
    return commits


class GitError(Exception):
    """A git command failed; the check reports it instead of passing."""


def _git(root, *args):
    proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True)
    if proc.returncode != 0:
        raise GitError("git %s failed: %s" % (
            " ".join(args), proc.stderr.decode("utf-8", "replace").strip() or "no stderr"))
    return proc.stdout.decode("utf-8", "replace")


def _labels(value):
    return [label.strip() for label in value.split(",") if label.strip()]


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(
        prog="argus_pr.py", description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--check", choices=("changelog", "text", "all"), default="all")
    ap.add_argument("--base", default="origin/main",
                    help="the branch to compare with when reading git (default: origin/main)")
    ap.add_argument("--changed-files",
                    help="name-status lines of the changed files, in place of git")
    ap.add_argument("--commits-file",
                    help="the branch's commits as sha, U+001F, message, U+001E records, in place of git")
    ap.add_argument("--head-ref", help="the pull request's branch (default: the current branch)")
    ap.add_argument("--labels", default="", help="the pull request's labels, comma separated")
    ap.add_argument("--title", help="the pull request title")
    ap.add_argument("--body-file", help="a file that holds the pull request body")
    args = ap.parse_args(argv)
    root = Path(root or ROOT)

    def merge_base():
        return _git(root, "merge-base", args.base, "HEAD").strip()

    def head_ref():
        if args.head_ref is not None:
            return args.head_ref
        return _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()

    def changelog():
        if args.changed_files:
            text = Path(args.changed_files).read_text(encoding="utf-8", errors="replace")
        else:
            text = _git(root, "diff", "--name-status", "-M", merge_base(), "HEAD")
        return changelog_problems(parse_changes(text), _labels(args.labels), head_ref())

    def text():
        if args.commits_file:
            records = Path(args.commits_file).read_text(encoding="utf-8", errors="replace")
        else:
            records = _git(root, "log", "--format=%h%x1f%B%x1e", merge_base() + "..HEAD")
        body = None
        if args.body_file:
            body = Path(args.body_file).read_text(encoding="utf-8", errors="replace")
        return pull_request_text_problems(args.title, body, parse_commits(records), head_ref())

    checks = {"changelog": changelog, "text": text}
    names = list(checks) if args.check == "all" else [args.check]
    failed = False
    for name in names:
        try:
            problems = checks[name]()
        except (GitError, OSError) as error:
            problems = [str(error)]
        if problems:
            failed = True
            for problem in problems:
                print(f"{name}: {problem}")
        else:
            print(f"{name}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
