#!/usr/bin/env python3
"""Tests for monthly_check.py, the monthly report on whether Jake's rule
files still work as the models change.

Every message in this file is made up. Jake did not type any of them. This
repository is public, so the tests on his real messages are kept in the
private repository, in stop_predictor/tests/test_is_stop_jakes_messages.py.

The standard the report applies is in memo_prompt_drift_check_2026-11-19.md.
It rests on three things the report counts in corpus.jsonl, where each row
pairs one assistant reply with the next thing Jake typed:

  * the share of replies that drew a stop, by month and by the model that
    wrote the reply. A stop is a message in which Jake says he could not
    read what was above it. A new model's share must not double against the
    model it replaced, once the new model has written enough replies to tell;
  * the share of replies carrying a character outside printable ASCII, and
  * the share of replies with a paragraph that opens in bold. Each of these
    must stay under 5 percent in every month.

Whether a message is a stop is the judgment everything else rests on, so
many of these tests are about it. Jake asked on 2026-11-19 that they include
his questions about what a bit of text means, which he often asks
rhetorically. A made-up example is "How does a table 'carry' a result?".
Those are stops even though they contain no phrase like "I don't
understand".

Run: python3 test_monthly_check.py   (or via the repo-root Makefile: make test)
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import monthly_check as mc  # noqa: E402


class TestWhatCountsAsAStop(unittest.TestCase):
    """Each message below is made up, one or two for each way Jake stops.
    Jake did not type any of them. The real messages the rule was built from
    cannot go in this public repository, so they are tested in the private
    repository, in stop_predictor/tests/test_is_stop_jakes_messages.py."""

    # Made-up messages that is_stop should count as stops.
    STOPS = [
        # He says outright that he could not read it.
        "I don't understand the second paragraph.",
        "I'm confused about \"it\" in that sentence.",
        "This reply is too long for me.",
        "\"A score for each stratum\" doesn't make sense as a heading.",
        # He asks what a quoted bit of text means.
        "What is a \"folded block\"?",
        "what does \"as long as it holds\" refer to?",
        # He asks it rhetorically, about a quoted phrase.
        "How does a table 'carry' a result?",
        # He says he does not know what was meant, with nothing quoted.
        "I don't know what you are asking or whether it matters.",
        "What are you talking about?",
        # He says there was too much text.
        "You are drowning me in text.",
        "I am overwhelmed. I wanted one short paragraph.",
        # He says he stopped reading.
        "I stopped reading the plan halfway through.",
        # He asks for plain language or calls the writing bad.
        "Plain language please.",
        "That last message is terrible and needs a style-audit.",
        # He cannot tell what decision is wanted from him.
        "I'm not sure what decisions you need from me next.",
        # He cannot tell what a word refers to.
        "Make \"They\" refer to something clear.",
    ]

    # Made-up messages that is_stop should not count as stops.
    NOT_STOPS = [
        # Asking what to do next is not a failure to read.
        "Ok. The table is done. What is next?",
        # A question about content he wants, with nothing quoted from a reply.
        "What is a good two-sentence summary?",
        # An instruction to start an agent, which mentions confusion only as
        # the thing the agent should look for.
        "Spawn a subagent to read the draft and report where I would be "
        "confused.",
        # Words from the stop families used for another purpose.
        "I stopped including the appendix after the second draft.",
        "Can you add the figure we are referring to in the text?",
        "Can I stop this session?",
        # A plain request for information.
        "What is the deadline for the revision?",
    ]

    def test_stops_are_counted(self):
        missed = [t for t in self.STOPS if not mc.is_stop(t)]
        self.assertEqual(missed, [])

    def test_other_messages_are_not_counted(self):
        wrong = [t for t in self.NOT_STOPS if mc.is_stop(t)]
        self.assertEqual(wrong, [])


class TestScriptCheckedRules(unittest.TestCase):
    """The two rules a script can check on every reply. Fenced code is
    exempt from both, as it is in CLAUDE.md."""

    def test_em_dash_in_prose_breaks_the_ascii_rule(self):
        self.assertTrue(mc.breaks_ascii("The test \u2014 a permutation test."))

    def test_unicode_inside_fenced_code_does_not(self):
        self.assertFalse(mc.breaks_ascii("Run this:\n\n```\necho \u2014\n```\n"))

    def test_plain_ascii_does_not(self):
        self.assertFalse(mc.breaks_ascii("The test --- a permutation test."))

    def test_paragraph_opening_in_bold_breaks_the_bold_rule(self):
        self.assertTrue(mc.opens_in_bold("First line.\n\n**What it gives up.** "
                                         "Three things."))

    def test_reply_opening_in_bold_breaks_it_too(self):
        self.assertTrue(mc.opens_in_bold("**The answer.** Yes."))

    def test_bold_label_in_a_list_item_does_not(self):
        """Bold labels on list items are house style in the rule files."""
        self.assertFalse(mc.opens_in_bold("Three steps:\n\n- **Note.** It writes."))

    def test_bold_inside_a_sentence_does_not(self):
        self.assertFalse(mc.opens_in_bold("The share is **not** a rate."))


def row(month, model, human="ok", assistant="a reply", day=15, hour=10):
    return {"ts": "%s-%02dT%02d:00:00Z" % (month, day, hour), "model": model,
            "assistant": assistant, "human": human, "session": "s",
            "project": "p"}


class TestMonthlyTable(unittest.TestCase):

    def test_counts_by_month_and_model(self):
        rows = ([row("2026-08", "claude-opus-5", human="I'm confused")] +
                [row("2026-08", "claude-opus-5")] * 3 +
                [row("2026-09", "claude-opus-5-5", assistant="a \u2014 b")])
        table = mc.table(rows)
        self.assertEqual(table[("2026-08", "claude-opus-5")],
                         {"replies": 4, "stops": 1, "non_ascii": 0, "bold": 0})
        self.assertEqual(table[("2026-09", "claude-opus-5-5")],
                         {"replies": 1, "stops": 0, "non_ascii": 1, "bold": 0})

    def test_reply_with_no_prose_is_left_out(self):
        """A turn after a reply that was only tool calls had nothing for Jake
        to stop on, so it is not in the denominator."""
        rows = [row("2026-08", "claude-opus-5", assistant="", human="too long")]
        self.assertEqual(mc.table(rows), {})


class TestNewModels(unittest.TestCase):

    def test_model_is_new_in_the_month_it_first_appears(self):
        rows = [row("2026-08", "claude-opus-5"), row("2026-09", "claude-opus-5"),
                row("2026-09", "claude-opus-5-5")]
        self.assertEqual(mc.new_models(rows, "2026-09"), ["claude-opus-5-5"])
        self.assertEqual(mc.new_models(rows, "2026-10"), [])

    def test_predecessor_is_the_last_model_of_the_same_family(self):
        """Opus 5.5 replaced Opus 5, not Fable 5.1, which ran beside it."""
        rows = [row("2026-08", "claude-opus-5"), row("2026-08", "claude-fable-5"),
                row("2026-09", "claude-fable-5-1"), row("2026-09", "claude-opus-5-5")]
        self.assertEqual(mc.predecessor(rows, "claude-opus-5-5"), "claude-opus-5")
        self.assertEqual(mc.predecessor(rows, "claude-fable-5-1"), "claude-fable-5")
        self.assertIsNone(mc.predecessor(rows, "claude-opus-5"))


class TestDoublingRule(unittest.TestCase):
    """The memo's standard: once a new model has written 435 replies, its
    stop share over those replies must not be double the share of the model
    it replaced over that model's last 435. With 435 replies each, a test at
    the 0.05 level has power 0.8 to detect a rise from 5 to 10 percent."""

    def rows(self, model, n, stops, month):
        out = []
        for i in range(n):
            human = "I don't understand" if i < stops else "ok"
            out.append(row(month, model, human=human, day=1 + i % 28,
                           hour=i % 24))
        return out

    def test_share_that_doubles_is_flagged(self):
        rows = (self.rows("claude-opus-5", 435, 22, "2026-08") +
                self.rows("claude-opus-5-5", 435, 50, "2026-10"))
        result = mc.doubling_check(rows, "claude-opus-5-5")
        self.assertTrue(result["flag"])
        self.assertEqual((result["old_stops"], result["new_stops"]), (22, 50))

    def test_share_that_rises_less_than_double_is_not_flagged(self):
        rows = (self.rows("claude-opus-5", 435, 22, "2026-08") +
                self.rows("claude-opus-5-5", 435, 30, "2026-10"))
        self.assertFalse(mc.doubling_check(rows, "claude-opus-5-5")["flag"])

    def test_too_few_replies_says_how_many_and_does_not_flag(self):
        rows = (self.rows("claude-opus-5", 435, 22, "2026-08") +
                self.rows("claude-opus-5-5", 100, 30, "2026-10"))
        result = mc.doubling_check(rows, "claude-opus-5-5")
        self.assertFalse(result["flag"])
        self.assertEqual(result["new_replies"], 100)
        self.assertFalse(result["enough"])

    def test_old_model_compared_on_its_last_replies(self):
        """The old model's early replies came under older rules, so the
        comparison uses its 435 most recent."""
        early = self.rows("claude-opus-5", 435, 200, "2026-06")
        late = self.rows("claude-opus-5", 435, 22, "2026-08")
        new = self.rows("claude-opus-5-5", 435, 30, "2026-10")
        result = mc.doubling_check(early + late + new, "claude-opus-5-5")
        self.assertEqual(result["old_stops"], 22)


class TestSampleForHandCheck(unittest.TestCase):
    """Each report prints 20 of the month's counted stops for Jake or a
    session to judge, because the stop rule makes mistakes no test here has
    seen. The same corpus and month give the same 20, so two people checking
    one report read the same messages."""

    def test_sample_is_twenty_stops_from_the_month_and_repeatable(self):
        rows = [row("2026-10", "claude-opus-5-5", human="I'm confused %d" % i,
                    day=1 + i % 28, hour=i % 24) for i in range(50)]
        rows += [row("2026-09", "claude-opus-5", human="I'm confused")]
        first = mc.stop_sample(rows, "2026-10")
        self.assertEqual(len(first), 20)
        self.assertTrue(all(r["ts"].startswith("2026-10") for r in first))
        self.assertEqual(first, mc.stop_sample(rows, "2026-10"))

    def test_month_with_few_stops_gives_them_all(self):
        rows = [row("2026-10", "claude-opus-5-5", human="too long")]
        self.assertEqual(len(mc.stop_sample(rows, "2026-10")), 1)


class TestReport(unittest.TestCase):

    def write(self, rows):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d))
        path = os.path.join(d, "corpus.jsonl")
        with open(path, "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        return path

    def test_rule_rate_at_or_above_five_percent_is_flagged(self):
        rows = ([row("2026-10", "claude-opus-5-5", assistant="a \u2014 b")] * 6 +
                [row("2026-10", "claude-opus-5-5")] * 94)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mc.main(["--corpus", self.write(rows), "--month", "2026-10"])
        self.assertEqual(code, 0)
        self.assertIn("non-ASCII", out.getvalue())
        self.assertIn("6 of 100", out.getvalue())

    def test_running_the_report_clears_the_new_model_notice(self):
        """The nightly job leaves new_model_notice.txt beside the corpus when
        a new model has written 435 replies, and the today skill shows it to
        Jake until he runs the report. Running the report is what the notice
        asks for, so a finished report deletes it."""
        corpus = self.write([row("2026-10", "claude-opus-5-5")])
        notice = os.path.join(os.path.dirname(corpus), "new_model_notice.txt")
        with open(notice, "w") as fh:
            fh.write("claude-opus-5-5 has now written 435 of your replies.\n")
        with contextlib.redirect_stdout(io.StringIO()):
            mc.main(["--corpus", corpus, "--month", "2026-10"])
        self.assertFalse(os.path.exists(notice))

    def test_empty_corpus_is_an_error(self):
        """An empty corpus would print a report with nothing to flag, which
        reads as a clean month."""
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(mc.main(["--corpus", self.write([]),
                                      "--month", "2026-10"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
