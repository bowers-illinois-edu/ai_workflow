#!/usr/bin/env python3
"""Tests for new_model_notice.py, which tells Jake when a new Claude model
has written enough of his replies for the monthly report to judge it.

The point. On 2026-11-19 Jake decided that whenever a new Claude model starts
writing his replies, Claude should check whether he stops more often on the
new model's replies than on the old model's. monthly_check.py makes that
comparison, but only once the new model has written 435 replies with prose,
because with fewer the comparison cannot tell a doubling from chance (the
memo gives power 0.8 to detect a rise from 5 to 10 percent at 435 replies
each). Nothing ran the report, so on 2026-12-07 Jake asked for a
notification. The nightly archive job runs this script, and when it prints
anything the job puts that text on his screen.

So the properties these tests protect are:

  * a model is announced once, on the first night it has 435 replies with
    prose, and never again;
  * a model that wrote a handful of replies, as Sonnet 5 did with one reply
    on 2026-09-10, is never announced;
  * the first run, when no record of announced models exists yet, announces
    nothing. The models that already have 435 replies at that point were in
    use before the notification existed, and announcing them would send Jake
    to check models he has been using for months;
  * the notice counts replies exactly as the report does, so it never sends
    Jake to a report that still says there are too few;
  * the message names the new model, the model the report will compare it
    with, and the whole command that runs the report.

Every corpus row in these tests is made up.

Run: python3 test_new_model_notice.py   (or via the repo-root Makefile: make test)
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import monthly_check as mc  # noqa: E402
import new_model_notice as nmn  # noqa: E402


def rows(model, n, month="2026-10", assistant="a reply"):
    """n made-up corpus rows written by one model in one month."""
    return [{"ts": "%s-%02dT%02d:%02d:00Z" % (month, 1 + i % 28, i % 24, i % 60),
             "model": model, "assistant": assistant, "human": "ok",
             "session": "s", "project": "p"} for i in range(n)]


class TestWhichModelsAreReady(unittest.TestCase):
    """models_ready(rows, announced) lists the models that have written at
    least 435 replies with prose and are not in `announced`."""

    def test_model_with_435_replies_is_ready(self):
        self.assertEqual(nmn.models_ready(rows("claude-opus-6", 435), set()),
                         ["claude-opus-6"])

    def test_model_with_434_replies_is_not_ready(self):
        self.assertEqual(nmn.models_ready(rows("claude-opus-6", 434), set()), [])

    def test_model_used_once_is_not_ready(self):
        """Sonnet 5 wrote one reply in September 2026. A one-off switch of
        model should not send Jake to run a report."""
        self.assertEqual(nmn.models_ready(rows("claude-sonnet-5", 1), set()), [])

    def test_replies_without_prose_do_not_count(self):
        """A turn after a reply that was only tool calls gave Jake nothing to
        stop on. The report leaves such turns out of the 435, so this count
        must leave them out too, or the notice would come before the report
        can judge the model."""
        data = rows("claude-opus-6", 434) + rows("claude-opus-6", 10, assistant="")
        self.assertEqual(nmn.models_ready(data, set()), [])

    def test_notice_and_report_count_the_same_replies(self):
        """The notice exists to send Jake to the report on the first night
        the report can judge the model. So the notice must count replies as
        the report does: a model is ready exactly when doubling_check in
        monthly_check.py has 435 of its replies to compare."""
        old = rows("claude-opus-5", 500, "2026-08")
        for n_prose in (434, 435):
            data = (old + rows("claude-opus-6", n_prose) +
                    rows("claude-opus-6", 20, assistant=""))
            report = mc.doubling_check(data, "claude-opus-6")
            self.assertEqual("claude-opus-6" in nmn.models_ready(data, set()),
                             report["new_replies"] >= 435)

    def test_announced_model_is_not_ready_again(self):
        self.assertEqual(nmn.models_ready(rows("claude-opus-6", 900),
                                          {"claude-opus-6"}), [])

    def test_rows_with_no_real_model_name_are_never_ready(self):
        """The corpus has 563 rows with an empty model name and 124 marked
        <synthetic>, which Claude Code writes for its own messages. Neither
        is a model that writes Jake's replies."""
        data = rows("", 500) + rows("<synthetic>", 500)
        self.assertEqual(nmn.models_ready(data, set()), [])


class TestNightlyRun(unittest.TestCase):
    """main(["--corpus", C, "--announced", A]) prints one notice for each
    model newly ready and adds it to the file A, one model name per line."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.corpus = os.path.join(self.dir, "corpus.jsonl")
        self.announced = os.path.join(self.dir, "models_announced.txt")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write_corpus(self, data):
        with open(self.corpus, "w") as fh:
            for r in data:
                fh.write(json.dumps(r) + "\n")

    def write_announced(self, models):
        with open(self.announced, "w") as fh:
            fh.write("".join(m + "\n" for m in models))

    def read_announced(self):
        with open(self.announced) as fh:
            return fh.read().split()

    def run_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nmn.main(["--corpus", self.corpus,
                             "--announced", self.announced])
        return code, out.getvalue()

    def test_first_run_announces_nothing_and_records_the_models_in_use(self):
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-opus-5-5", 500, "2026-10"))
        code, out = self.run_main()
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(sorted(self.read_announced()),
                         ["claude-opus-5", "claude-opus-5-5"])

    def test_first_run_does_not_record_a_model_still_short_of_435(self):
        """Fable 5.2 had 270 replies on 2026-12-07. It should be announced on
        the night it reaches 435, so the first run must leave it out."""
        self.write_corpus(rows("claude-fable-5-1", 500, "2026-09") +
                          rows("claude-fable-5-2", 270, "2026-11"))
        self.run_main()
        self.assertEqual(self.read_announced(), ["claude-fable-5-1"])

    def test_new_model_is_announced_with_its_predecessor_and_the_command(self):
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-opus-5-5", 435, "2026-10"))
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("claude-opus-5-5", out)
        # The predecessor, by name: "claude-opus-5" not followed by "-5".
        self.assertRegex(out, r"claude-opus-5(?![-\w])")
        self.assertIn("scripts/monthly_check.py", out)
        self.assertIn("claude-opus-5-5", self.read_announced())

    def test_command_in_the_notice_runs_the_report_on_this_corpus(self):
        """Jake should be able to act on the notice without looking anything
        up, so it carries the whole command, with the corpus it read."""
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-opus-5-5", 435, "2026-10"))
        code, out = self.run_main()
        self.assertIn("python3 scripts/monthly_check.py --corpus " + self.corpus,
                      out)

    def test_command_in_the_notice_gives_the_comparison(self):
        """The report compares a new model with its predecessor only for the
        month it names, and only for models that first appeared in that
        month. A model usually reaches 435 replies a month or more after its
        first reply, so a command that let the report default to the latest
        month would print no comparison at all. Running the command the
        notice gives must print the comparison, with enough replies."""
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-opus-6", 300, "2026-10") +
                          rows("claude-opus-6", 135, "2026-11"))
        code, out = self.run_main()
        command = out.split("monthly_check.py", 1)[1].split()
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            mc.main(command)
        self.assertIn("New model claude-opus-6, replacing claude-opus-5",
                      report.getvalue())
        self.assertNotIn("Too few replies", report.getvalue())

    def test_model_with_no_earlier_model_of_its_family_says_so(self):
        """The report compares a new model with the last model of the same
        family (Opus with Opus, Fable with Fable). A model of a new family has
        nothing to compare with, and the notice must say so rather than name
        a predecessor the report will not use."""
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-lyric-1", 435, "2026-10"))
        code, out = self.run_main()
        self.assertIn("claude-lyric-1", out)
        self.assertIsNone(mc.predecessor(
            rows("claude-opus-5", 500, "2026-08") +
            rows("claude-lyric-1", 435, "2026-10"), "claude-lyric-1"))
        self.assertIn("no earlier model of its family", out)

    def test_model_is_announced_only_once(self):
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500, "2026-08") +
                          rows("claude-opus-5-5", 435, "2026-10"))
        self.run_main()
        code, out = self.run_main()
        self.assertEqual((code, out), (0, ""))

    def test_nothing_new_prints_nothing(self):
        """The nightly job sends a notification whenever this script prints
        anything, so a night with no new model must print nothing at all."""
        self.write_announced(["claude-opus-5"])
        self.write_corpus(rows("claude-opus-5", 500))
        self.assertEqual(self.run_main(), (0, ""))

    def test_missing_corpus_is_an_error(self):
        """A missing corpus means the nightly rebuild failed. Treating it as
        a night with no new model would hide that."""
        with contextlib.redirect_stderr(io.StringIO()):
            code, out = self.run_main()
        self.assertEqual((code, out), (1, ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
