#!/usr/bin/env python3
"""daily_archive.sh must not report a turn typed while it was running.

On six mornings in December 2026 the job told Jake that the corpus was
missing a turn. Each time the turn had been typed after the job copied the
sessions and before it wrote the corpus, and the next night's copy held it.

The test runs the real script under a temporary HOME. A stand-in for python3
runs the real one and, as soon as the copy step ends, writes a new session
stamped with the current time. That puts the turn in the gap on every run.

Run: python3 test_daily_archive_turn_during_run.py
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_daily_archive import corpus_turns, run_job, session  # noqa: E402

# %s: the real python3, then the live project folder.
STAND_IN = """#!/bin/bash
"%s" "$@"
status=$?
case "$1" in
  */archive_transcripts.py)
    now="$(date -u +%%Y-%%m-%%dT%%H:%%M:%%S.999Z)"
    printf '{"type":"user","timestamp":"%%s","origin":{"kind":"human"},"message":{"role":"user","content":"typed during the job"}}\\n' "$now" \\
      > "%s/during.jsonl"
    ;;
esac
exit $status
"""


class TestTurnTypedWhileTheJobRuns(unittest.TestCase):

    def test_no_report_and_the_next_night_has_the_turn(self):
        with tempfile.TemporaryDirectory() as home:
            session(home, "proj", "aug", "typed in August",
                    "2026-08-20T10:00:00Z")
            bindir = os.path.join(home, "bin")
            os.makedirs(bindir)
            stand_in = os.path.join(bindir, "python3")
            with open(stand_in, "w") as fh:
                fh.write(STAND_IN % (sys.executable, os.path.join(
                    home, ".claude", "projects", "proj")))
            os.chmod(stand_in, 0o755)
            kept = os.path.join(home, "Claude_Transcript_Archive")

            result = run_job(home, {"PATH": bindir + ":" + os.environ["PATH"]},
                             check=False)
            # The turn must really have missed the corpus, or this test would
            # pass without testing anything.
            self.assertEqual(corpus_turns(os.path.join(kept, "corpus.jsonl")),
                             ["typed in August"])
            with open(os.path.join(kept, "corpus_check.txt")) as fh:
                self.assertEqual(fh.read(), "")
            self.assertEqual(result.returncode, 0)

            run_job(home)
            self.assertEqual(corpus_turns(os.path.join(kept, "corpus.jsonl")),
                             ["typed in August", "typed during the job"])


if __name__ == "__main__":
    unittest.main()
