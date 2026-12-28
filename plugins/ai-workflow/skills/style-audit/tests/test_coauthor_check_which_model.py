#!/usr/bin/env python3
"""Tests of which company's model reads a draft in coauthor_check.py.

The rule, which Jake set on 2026-12-27: Codex must not have to call Claude.
So the program that runs coauthor_check.py decides who reads the draft.

  * Claude Code runs it: Claude reads the draft, through `claude -p`.
  * Codex runs it: an OpenAI model reads the draft, through `codex exec`.
    OpenAI already receives what Jake works on in Codex, so the draft goes
    to no other company.
  * Anything else runs it, OpenCode with a Lumen model for instance: no
    model reads the draft, and the output says so. On 2026-10-28 Jake ruled
    that an open-weight model must not call a model that runs in the cloud.

Until this change the script started `claude -p` wherever it ran. In one
Codex session that began on 2026-12-13, 12 runs reached Claude. Others
failed because Codex blocks the network for the commands it runs.

How the script can tell. Claude Code sets CLAUDECODE=1 in every shell it
starts. Codex sets CODEX_THREAD_ID (seen in codex-cli 0.180.0 on
2026-12-27). When both are set, Codex was started from a Claude Code shell
or the other way around, and the script cannot tell which. It then treats
the shell as Codex's, because that choice never sends a draft from Codex to
Claude.

The tests are offline. subprocess.Popen is replaced with a stand-in that
records each command and starts nothing.

Run: python3 test_coauthor_check_which_model.py
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "scripts"))
import coauthor_check as cc  # noqa: E402

DRAFT = "We reject at the 0.05 level. The weather was fine that day."
FINDING = ('[{"q": 1, "quote": "The weather was fine that day.", '
           '"why": "Why would I care?", "fix": "DELETE"}]')

CLAUDE_CODE = {"CLAUDECODE": "1"}
CODEX = {"CODEX_THREAD_ID": "01a2b969"}
OPENCODE = {"OPENCODE": "1"}


class FakePopen:
    """Stands in for subprocess.Popen: records the command, its input, and
    its environment, then answers with `answer` and `returncode`."""

    calls = []
    answer = FINDING
    errors = ""
    code = 0

    def __init__(self, cmd, *args, **kwargs):
        self.call = {"cmd": list(cmd), "env": kwargs.get("env") or {},
                     "input": None}
        FakePopen.calls.append(self.call)
        self.pid = 0
        self.returncode = FakePopen.code

    def communicate(self, text=None, *args, **kwargs):
        self.call["input"] = text
        return (FakePopen.answer, FakePopen.errors)


class WhichModelCase(unittest.TestCase):

    def setUp(self):
        FakePopen.calls = []
        FakePopen.answer, FakePopen.errors, FakePopen.code = FINDING, "", 0
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.draft = os.path.join(tmp.name, "memo.md")
        self.reader = os.path.join(tmp.name, "reader.md")
        with open(self.draft, "w") as handle:
            handle.write(DRAFT)
        with open(self.reader, "w") as handle:
            handle.write("He is a statistician.")

    def run_check(self, marks, *extra):
        """Run the script as a shell with these marks would. Returns the
        exit code and everything printed."""
        # The marks of the shell running this test must not leak in: the
        # tests run inside Claude Code and inside Codex.
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("CLAUDE", "CODEX", "OPENCODE"))}
        env.update(marks)
        out = io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(cc.subprocess, "Popen", FakePopen), \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(out):
            code = cc.main([self.draft, "--reader", self.reader] + list(extra))
        return code, out.getvalue()

    def programs(self):
        return [os.path.basename(c["cmd"][0]) for c in FakePopen.calls]


class InClaudeCode(WhichModelCase):

    def test_claude_reads_the_draft(self):
        code, out = self.run_check(CLAUDE_CODE)
        self.assertEqual(self.programs(), ["claude"])
        self.assertIn(DRAFT, FakePopen.calls[0]["input"])
        self.assertIn("The weather was fine that day.", out)
        self.assertEqual(code, 0)


class InCodex(WhichModelCase):

    def test_an_openai_model_reads_the_draft_and_claude_does_not(self):
        code, out = self.run_check(CODEX)
        self.assertEqual(self.programs(), ["codex"])
        self.assertEqual(FakePopen.calls[0]["cmd"][1], "exec")
        self.assertIn(DRAFT, FakePopen.calls[0]["input"])
        self.assertIn("The weather was fine that day.", out)
        self.assertEqual(code, 0)

    def test_codex_wins_when_both_marks_are_set(self):
        self.run_check(dict(CLAUDE_CODE, **CODEX))
        self.assertEqual(self.programs(), ["codex"])

    def test_a_failed_openai_call_does_not_fall_back_to_claude(self):
        # Codex blocks the network unless the command is approved, so this
        # failure will happen. The writer must see why, and must not take
        # the failure for a draft with no faults.
        FakePopen.answer, FakePopen.code = "", 1
        FakePopen.errors = "error: network access is blocked"
        code, out = self.run_check(CODEX)
        self.assertEqual(self.programs(), ["codex"])
        self.assertNotEqual(code, 0)
        self.assertIn("network access is blocked", out)

    def test_the_claude_model_name_is_not_passed_to_codex(self):
        # The default model name, "sonnet", means nothing to OpenAI.
        self.run_check(CODEX)
        self.assertNotIn(cc.DEFAULT_MODEL, FakePopen.calls[0]["cmd"])

    def test_a_model_the_writer_names_is_passed_to_codex(self):
        self.run_check(CODEX, "--model", "some-openai-model")
        self.assertIn("some-openai-model", FakePopen.calls[0]["cmd"])

    def test_the_reading_changes_no_file_and_saves_no_session(self):
        # `codex exec` starts an agent that can run commands. This one only
        # reads, and the draft is private, so no session file keeps a copy.
        self.run_check(CODEX)
        cmd = FakePopen.calls[0]["cmd"]
        self.assertIn("read-only", cmd)
        self.assertIn("--ephemeral", cmd)

    def test_jakes_hooks_know_that_this_is_a_reader(self):
        # Without the mark, the hook on each message tells the reader to
        # check its own answer with style_gate.py. That happened in the
        # first trial call on 2026-12-27.
        self.run_check(CODEX)
        self.assertEqual(FakePopen.calls[0]["env"].get(cc.READER_MARK), "1")


class AnywhereElse(WhichModelCase):

    def test_no_program_is_started(self):
        for marks in (OPENCODE, {}):
            with self.subTest(marks=marks):
                self.run_check(marks)
                self.assertEqual(FakePopen.calls, [])

    def test_naming_a_model_does_not_get_around_the_rule(self):
        self.run_check(OPENCODE, "--model", "sonnet")
        self.assertEqual(FakePopen.calls, [])

    def test_the_output_says_that_no_model_read_the_draft(self):
        # Silence, or a count of zero findings, would look like a draft
        # that was read and had no faults.
        code, out = self.run_check(OPENCODE)
        self.assertIn("No model read this draft", out)
        self.assertNotIn("Checked in", out)
        self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
