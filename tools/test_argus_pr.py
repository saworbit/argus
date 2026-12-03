"""Tests for tools/argus_pr.py and the workflow that runs it."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest

import argus_pr as pr

ROOT = Path(__file__).resolve().parent.parent
EN, EM = chr(0x2013), chr(0x2014)


class ChangelogTests(unittest.TestCase):
    def problems(self, lines, labels=(), head_ref="feat/x"):
        return pr.changelog_problems(pr.parse_changes("\n".join(lines)), list(labels), head_ref)

    def test_a_source_change_without_an_entry_fails(self):
        problems = self.problems(["M\tsrc/argus.qc"])
        self.assertEqual(len(problems), 1)
        self.assertIn("src/argus.qc", problems[0])
        self.assertIn("no-changelog", problems[0])

    def test_a_new_fragment_is_an_entry(self):
        self.assertEqual(self.problems(["M\tsrc/argus.qc", "A\tchangelog.d/fix-x.md"]), [])

    def test_a_changed_fragment_is_an_entry(self):
        self.assertEqual(self.problems(["M\ttools/argus_lab.py", "M\tchangelog.d/fix-x.md"]), [])

    def test_a_direct_changelog_edit_is_an_entry(self):
        self.assertEqual(self.problems(["M\tdocs/lab-spine.md", "M\tCHANGELOG.md"]), [])

    def test_a_deleted_fragment_is_not_an_entry(self):
        self.assertEqual(len(self.problems(["M\tsrc/argus.qc", "D\tchangelog.d/old.md"])), 1)

    def test_the_gitkeep_is_not_an_entry(self):
        self.assertEqual(len(self.problems(["M\tsrc/argus.qc", "A\tchangelog.d/.gitkeep"])), 1)

    def test_tests_alone_need_no_entry(self):
        lines = ["M\ttools/test_argus_lab.py", "A\ttools/fixtures/x.json",
                 "M\ttools/testdata/a.log", "M\ttools/argus_mcp/tests/cli.rs",
                 "A\ttools/argus_mcp/testdata/b.dem", "M\ttools/argus_mcp/fuzz/Cargo.toml"]
        self.assertEqual(self.problems(lines), [])

    def test_a_test_helper_that_is_not_a_suite_needs_an_entry(self):
        self.assertEqual(len(self.problems(["M\ttools/argus_test_helpers.py"])), 1)

    def test_the_label_and_dependabot_skip_the_rule(self):
        self.assertEqual(self.problems(["M\tsrc/argus.qc"], labels=["no-changelog"]), [])
        self.assertEqual(self.problems(["M\tsrc/argus.qc"], head_ref="dependabot/cargo/x"), [])

    def test_compare_api_words_and_renames(self):
        changes = pr.parse_changes(
            "renamed\tchangelog.d/a.md\tchangelog.d/b.md\nmodified\tsrc/argus.qc\n")
        self.assertEqual(changes, [("R", ("changelog.d/a.md", "changelog.d/b.md")),
                                   ("M", ("src/argus.qc",))])
        self.assertEqual(pr.changelog_problems(changes, [], "feat/x"), [])

    def test_git_rename_status_with_a_score(self):
        changes = pr.parse_changes("R087\ttools/old.py\ttools/new.py")
        self.assertEqual(changes, [("R", ("tools/old.py", "tools/new.py"))])

    def test_an_empty_change_list_needs_nothing(self):
        self.assertEqual(self.problems([]), [])


class TextTests(unittest.TestCase):
    def test_clean_text_passes(self):
        self.assertEqual(pr.text_problems("title", "Route dm6 bots around the rocket ledge"), [])

    def test_each_rule(self):
        cases = {
            f"Fix the lift {EM} again": "dash",
            f"Fix the lift {EN} again": "dash",
            "Co-authored-by: someone <a@b>": "co-author",
            "Generated with a tool": "generated-by",
            "Written with Claude": '"Claude"',
            "Asked Codex to do it": '"Codex"',
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                problems = pr.text_problems("body", text)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(expected, problems[0])

    def test_lower_case_names_and_file_names_pass(self):
        for text in ("Branch codex/dm4-walkway", "Keep CLAUDE.md ignored", "a generated graph"):
            with self.subTest(text=text):
                self.assertEqual(pr.text_problems("body", text), [])

    def test_fenced_lines_are_checked_for_trailers_only(self):
        body = f"Output:\n```\nlava {EM} 4\nClaude\nCo-authored-by: x\n```\nDone."
        problems = pr.text_problems("body", body)
        self.assertEqual(problems, ["body line 5: remove the co-author trailer."])

    def test_lines_are_numbered_in_long_text(self):
        problems = pr.text_problems("body", f"one\ntwo {EM} three")
        self.assertEqual(problems, ["body line 2: replace the dash with a full stop or a comma."])

    def test_dependabot_keeps_its_title_and_body_but_not_its_commits(self):
        commits = [("abc1234", f"Bump x\n\nCo-authored-by: y {EM}")]
        problems = pr.pull_request_text_problems(
            f"Bump x {EM} y", "Copilot notes", commits, "dependabot/pip/x")
        self.assertEqual(len(problems), 2)
        self.assertTrue(all(p.startswith("commit abc1234") for p in problems))

    def test_the_report_is_capped(self):
        body = "\n".join(f"line {EM} {n}" for n in range(30))
        self.assertEqual(len(pr.pull_request_text_problems("t", body, [], "feat/x")),
                         pr.MAX_TEXT_PROBLEMS)

    def test_commit_records(self):
        text = "abc1234\x1fFirst\n\nBody\n\x1e\ndef5678\x1fSecond\n\x1e\n"
        self.assertEqual(pr.parse_commits(text),
                         [("abc1234", "First\n\nBody"), ("def5678", "Second")])


def _git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class CommandTests(unittest.TestCase):
    def run_main(self, *argv, root=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = pr.main(list(argv), root=root)
        return code, out.getvalue()

    def test_files_from_ci(self):
        with tempfile.TemporaryDirectory() as td:
            changed = Path(td, "changed.txt")
            changed.write_text("modified\tsrc/argus.qc\n", encoding="utf-8")
            commits = Path(td, "commits.txt")
            commits.write_text(f"abc1234\x1fFix it {EM} now\n\x1e\n", encoding="utf-8")
            body = Path(td, "body.md")
            body.write_text("I fixed it.\n", encoding="utf-8")
            code, out = self.run_main(
                "--changed-files", str(changed), "--commits-file", str(commits),
                "--head-ref", "feat/x", "--title", "Fix it", "--body-file", str(body))
            self.assertEqual(code, 1)
            self.assertIn("changelog: src/argus.qc changes", out)
            self.assertIn("text: commit abc1234: replace the dash", out)

            code, out = self.run_main(
                "--check", "changelog", "--changed-files", str(changed),
                "--head-ref", "feat/x", "--labels", "documentation, no-changelog")
            self.assertEqual((code, out.strip()), (0, "changelog: ok"))

    def test_a_real_repository(self):
        with tempfile.TemporaryDirectory() as td:
            _git(td, "init", "-q", "-b", "main")
            _git(td, "config", "user.email", "maintainer@example.com")
            _git(td, "config", "user.name", "Maintainer")
            Path(td, "src").mkdir()
            Path(td, "src", "argus.qc").write_text("// one\n", encoding="utf-8")
            _git(td, "add", "-A")
            _git(td, "commit", "-q", "-m", "Start")
            _git(td, "checkout", "-q", "-b", "fix/lift")
            Path(td, "src", "argus.qc").write_text("// two\n", encoding="utf-8")
            _git(td, "commit", "-q", "-am", "Hold the lift")

            code, out = self.run_main("--base", "main", root=td)
            self.assertEqual(code, 1)
            self.assertIn("changelog: src/argus.qc changes", out)
            self.assertIn("text: ok", out)

            Path(td, "changelog.d").mkdir()
            Path(td, "changelog.d", "lift-hold.md").write_text(
                "Fixed\nHold the lift.\n", encoding="utf-8")
            _git(td, "add", "-A")
            _git(td, "commit", "-q", "-m", f"Add the entry {EM} late")
            code, out = self.run_main("--base", "main", "--title", "Hold the lift", root=td)
            self.assertEqual(code, 1)
            self.assertIn("changelog: ok", out)
            self.assertIn("text: commit ", out)

    def test_a_missing_base_fails_loudly(self):
        code, out = self.run_main("--check", "changelog", "--base", "no/such/ref",
                                  "--head-ref", "feat/x")
        self.assertEqual(code, 1)
        self.assertIn("no/such/ref", out)


class WorkflowTests(unittest.TestCase):
    workflow = ROOT / ".github" / "workflows" / "pull-requests.yml"

    def test_it_runs_again_when_the_text_or_labels_change(self):
        text = self.workflow.read_text(encoding="utf-8")
        for event in ("opened", "edited", "reopened", "synchronize", "labeled", "unlabeled"):
            with self.subTest(event=event):
                self.assertIn(event, text)

    def test_scripts_read_the_event_only_through_env(self):
        lines = self.workflow.read_text(encoding="utf-8").splitlines()
        in_run = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("run:"):
                in_run = True
            elif in_run and stripped and not line.startswith(" " * 10):
                in_run = False
            if in_run:
                with self.subTest(line=line):
                    self.assertNotIn("${{", line)

    def test_both_checks_run(self):
        text = self.workflow.read_text(encoding="utf-8")
        self.assertIn("name: changelog entry", text)
        self.assertIn("name: pull request text", text)
        self.assertIn("--check changelog", text)
        self.assertIn("--check text", text)


if __name__ == "__main__":
    unittest.main()
