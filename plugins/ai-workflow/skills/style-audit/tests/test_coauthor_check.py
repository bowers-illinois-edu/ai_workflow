"""Tests for coauthor_check.py, the short check of a draft against one
named reader.

The point of the check is that it may only shorten a draft or swap words in
it. The gate's second reader asked for definitions, and each fix made the
draft longer (2026-12-13: a summary grew from two pages to three in two
runs). So the tests that matter are the ones on what the check refuses:
a finding that quotes text the draft does not contain, and a replacement
that is longer than what it replaces by more than a few words. No test
calls a model.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import coauthor_check as cc  # noqa: E402

DRAFT = ("The p-value is a count divided by 1770. An assignment treats two "
         "units. CMRSS adds in floating point. We reject at the 0.05 level.")


class KeepFindings(unittest.TestCase):
    def test_a_deletion_of_quoted_text_is_kept(self):
        kept, dropped = cc.keep_findings(
            [{"q": 1, "quote": "An assignment treats two units.",
              "why": "not needed", "fix": "DELETE"}], DRAFT)
        self.assertEqual(len(kept), 1)
        self.assertEqual(dropped, [])

    def test_a_quote_the_draft_does_not_contain_is_dropped(self):
        kept, dropped = cc.keep_findings(
            [{"q": 1, "quote": "The count is 59.", "why": "x",
              "fix": "DELETE"}], DRAFT)
        self.assertEqual(kept, [])
        self.assertEqual(dropped[0][1], "quote not in the draft")

    def test_a_quote_that_differs_only_in_line_breaks_is_found(self):
        kept, _ = cc.keep_findings(
            [{"q": 2, "quote": "An assignment\ntreats two   units.",
              "why": "x", "fix": "Two units are treated."}], DRAFT)
        self.assertEqual(len(kept), 1)

    def test_a_replacement_much_longer_than_the_quote_is_dropped(self):
        # This is the fault of the gate's reader: the fix adds sentences.
        long_fix = ("CMRSS adds the scores in R's arithmetic, which stores "
                    "numbers to about 16 digits, and this matters because "
                    "the rounding can change which of two sums is larger "
                    "and therefore the p-value that we report to readers.")
        kept, dropped = cc.keep_findings(
            [{"q": 3, "quote": "CMRSS adds in floating point.", "why": "x",
              "fix": long_fix}], DRAFT)
        self.assertEqual(kept, [])
        self.assertEqual(dropped[0][1], "the fix adds text")

    def test_a_replacement_a_few_words_longer_is_kept(self):
        kept, _ = cc.keep_findings(
            [{"q": 3, "quote": "CMRSS adds in floating point.", "why": "x",
              "fix": "CMRSS adds with R's arithmetic, which rounds to 16 "
                     "digits."}], DRAFT)
        self.assertEqual(len(kept), 1)

    def test_a_finding_without_a_question_from_1_to_3_is_dropped(self):
        kept, dropped = cc.keep_findings(
            [{"q": 7, "quote": "We reject at the 0.05 level.", "why": "x",
              "fix": "DELETE"}], DRAFT)
        self.assertEqual(kept, [])


class Prompt(unittest.TestCase):
    def test_prompt_carries_reader_job_limit_and_draft(self):
        prompt = cc.build_prompt(DRAFT, reader="READER TEXT", point="POINT",
                                 job="choose an option", pages=2)
        for part in ("READER TEXT", "POINT", "choose an option", DRAFT,
                     "2 pages"):
            self.assertIn(part, prompt)

    def test_prompt_forbids_additions(self):
        prompt = cc.build_prompt(DRAFT, reader="R", point="", job="j",
                                 pages=1)
        self.assertIn("Never propose adding", prompt)


class Parse(unittest.TestCase):
    def test_json_inside_a_code_fence_is_read(self):
        raw = 'Here:\n```json\n[{"q": 1, "quote": "a", "why": "b", "fix": "DELETE"}]\n```'
        self.assertEqual(cc.parse_findings(raw)[0]["quote"], "a")

    def test_output_with_no_array_gives_none(self):
        self.assertIsNone(cc.parse_findings("no findings today"))


if __name__ == "__main__":
    unittest.main()
