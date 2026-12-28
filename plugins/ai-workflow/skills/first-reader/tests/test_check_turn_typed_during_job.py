#!/usr/bin/env python3
"""Tests of --check for turns typed while the nightly job is running.

The job copies the sessions into the archive, builds the corpus from the
archive, and then counts turns per month. A turn typed after the copy is not
in the archive, so it cannot be in the corpus until the next night. Until
2026-12-28 the check counted every turn typed before the corpus file was
written, which includes such a turn, and on six mornings in December 2026
Jake was told that a turn was missing when none had been lost.

The job knows when it started. These tests ask --check to take that time as
--typed-before and to count only turns typed before it, in the transcripts
and in the corpus alike. A turn typed before the job started and absent from
the corpus is still a loss and must still be reported.

Every transcript here is made up.

Run: python3 test_check_turn_typed_during_job.py
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "scripts"))
import mine_transcripts as mt  # noqa: E402

# The job starts at 15:30:00. BEFORE is typed ahead of it, DURING while it runs.
START = "2026-12-14T15:30:00"
BEFORE = "2026-12-14T15:10:00.000Z"
DURING = "2026-12-14T15:30:40.000Z"


def write_turns(root, session, turns):
    """One session file under root holding (timestamp, text) typed turns."""
    folder = os.path.join(root, "p")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, session + ".jsonl"), "w") as fh:
        for ts, text in turns:
            fh.write(json.dumps(
                {"type": "user", "timestamp": ts, "origin": {"kind": "human"},
                 "message": {"role": "user", "content": text}}) + "\n")


class TestTurnTypedDuringTheJob(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.live = os.path.join(self.tmp.name, "live")
        self.arch = os.path.join(self.tmp.name, "arch")
        self.corpus = os.path.join(self.tmp.name, "corpus.jsonl")

    def build_corpus(self):
        with open(self.corpus, "w") as fh:
            for row in mt.mine(self.arch):
                fh.write(json.dumps(row) + "\n")
        # The corpus file is finished after both turns were typed, as it was
        # on the mornings of the false reports.
        os.utime(self.corpus, (1797262500, 1797262500))  # 15:35:00 UTC

    def check(self, *extra):
        """Exit status and printed lines of the command the job runs."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = mt.main(["--check", self.corpus, "--root", self.arch,
                              "--live", self.live] + list(extra))
        return status, out.getvalue()

    def test_turn_typed_while_the_job_ran_is_not_reported(self):
        """The false report of 2026-12-14. The copy held one turn, and Jake
        typed a second one before the corpus was written."""
        write_turns(self.arch, "s", [(BEFORE, "first")])
        write_turns(self.live, "s", [(BEFORE, "first"), (DURING, "second")])
        self.build_corpus()
        self.assertEqual(self.check("--typed-before", START), (0, ""))

    def test_turn_typed_before_the_job_and_absent_is_reported(self):
        """Ending the false reports must not hide a real loss: here the copy
        never held a turn typed twenty minutes before the job started."""
        os.makedirs(self.arch)
        write_turns(self.live, "s", [(BEFORE, "lost")])
        self.build_corpus()
        self.assertEqual(self.check("--typed-before", START),
                         (1, "2026-12 live 1 0\n"))

    def test_turn_caught_during_the_job_does_not_hide_a_lost_one(self):
        """The copy can catch a turn typed just after the job started. If the
        check counted that turn in the corpus and not in the transcripts, it
        would make up for a lost turn and the counts would agree, 1 and 1. So
        both counts must stop at the same time."""
        write_turns(self.arch, "kept", [(DURING, "caught by the copy")])
        write_turns(self.live, "kept", [(DURING, "caught by the copy")])
        write_turns(self.live, "lost", [(BEFORE, "lost")])
        self.build_corpus()
        self.assertEqual(self.check("--typed-before", START),
                         (1, "2026-12 live 1 0\n"))


if __name__ == "__main__":
    unittest.main()
