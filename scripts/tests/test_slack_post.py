#!/usr/bin/env python3
"""Tests for slack_post.py, which posts one message from the nightly archive
job to a Slack channel that Jake reads when he chooses.

The point. Jake said on 2026-12-07 that he dislikes desktop notifications:
one he clicked did nothing, and they arrive when he wants to start work.
He no longer asks the today skill what to work on every morning, so a
message shown only there could wait unseen for weeks. He chose Slack: a
message posted to a channel waits until he opens the channel.

Slack accepts a post from a script at an incoming webhook, a web address
tied to one channel. Anyone who has the address can post to the channel, so
the address is a secret. It is kept in a file on Jake's machine, outside
every repository, and slack_post.py reads it from there.

So the properties these tests protect are:

  * the words Jake reads in Slack are the words the job sent, whole, and
    a command in them can be copied and run, which means Slack must not
    apply its own formatting to it;
  * the script says plainly, by its exit status, whether the message
    reached Slack, because the nightly job falls back to another way of
    telling Jake when it did not;
  * the secret address never appears in anything the script prints, since
    what it prints goes into a log file that is backed up.

No test posts to Slack. Each posts to a stand-in server on this machine
(slack_stand_in.py), and every message is made up.

Run: python3 test_slack_post.py   (or via the repo-root Makefile: make test)
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import slack_post  # noqa: E402
from slack_stand_in import SlackStandIn, closed_port_url  # noqa: E402

# A made-up message of the kind the job sends. Its second line is a command
# Jake will copy, and it holds the characters Slack treats specially: "&",
# and the "_" and "~" that Slack's formatting turns into italics and
# strikethrough.
MESSAGE = ("claude-opus-6 has now written 435 of your replies. To run the report:\n"
           "    cd ~/repos/ai_workflow && python3 scripts/monthly_check.py "
           "--corpus ~/Claude_Transcript_Archive/corpus.jsonl --month 2026-10")


class TestSlackPost(unittest.TestCase):
    """main(["--webhook-file", F, MESSAGE]) posts MESSAGE to the address in
    the file F and returns 0 when Slack accepted it, 1 otherwise."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.file = os.path.join(self.dir, "slack_webhook")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write_address(self, url):
        with open(self.file, "w") as fh:
            fh.write(url + "\n")

    def run_main(self, message=MESSAGE, extra=()):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = slack_post.main(["--webhook-file", self.file, *extra, message])
        return code, out.getvalue() + err.getvalue()

    def test_message_arrives_whole(self):
        """Two lines, with the indented command on the second, are shown as
        they were sent, "&&" included. The file ends in a newline, as files
        saved from an editor do, and the address must still work."""
        with SlackStandIn() as slack:
            self.write_address(slack.url)
            code, printed = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(slack.shown(), [MESSAGE])

    def test_command_is_not_reformatted_by_slack(self):
        """Slack's own formatting would show the "_" in ai_workflow and
        monthly_check as the start of italics and "~" as strikethrough, and
        Jake would copy a command with characters missing. So the post asks
        Slack to apply no formatting ("mrkdwn": false, the switch Slack's
        documentation gives), and it writes "&" as "&amp;" as that
        documentation requires, since a bare "&" is a control character."""
        with SlackStandIn() as slack:
            self.write_address(slack.url)
            self.run_main()
        sent = slack.payloads()[0]
        self.assertIs(sent.get("mrkdwn"), False)
        self.assertIn("&amp;&amp;", sent["text"])
        self.assertNotIn(" && ", sent["text"])

    def test_post_is_labelled_as_json(self):
        """Slack's guide to incoming webhooks sends the post with the header
        Content-type: application/json. Without it a web client labels the
        post as a form, and Slack may refuse it."""
        with SlackStandIn() as slack:
            self.write_address(slack.url)
            self.run_main()
        self.assertTrue(slack.content_types[0].startswith("application/json"),
                        slack.content_types)

    def test_no_webhook_file_fails_and_posts_nothing(self):
        """A machine where Jake has not set Slack up has no file. The job
        must be able to tell, so that it tells him another way."""
        code, printed = self.run_main()
        self.assertEqual(code, 1)

    def test_slack_out_of_reach_fails(self):
        self.write_address(closed_port_url())
        code, printed = self.run_main()
        self.assertEqual(code, 1)

    def test_slack_refusing_the_post_fails(self):
        """Slack answers 403 or 404 when a webhook has been revoked. A
        refused message did not reach Jake."""
        with SlackStandIn(status=404) as slack:
            self.write_address(slack.url)
            code, printed = self.run_main()
        self.assertEqual(code, 1)

    def test_file_that_holds_no_address_fails_without_printing_it(self):
        """On 2026-12-07 the file held the text of a shell command for a
        minute, because the command was the last thing Jake had copied. The
        script must fail, so the job tells him another way, and must not
        print what the file holds, which could be a mangled secret."""
        with open(self.file, "w") as fh:
            fh.write("mkdir -p ~/.config/made-up-secret && pbpaste\n")
        code, printed = self.run_main()
        self.assertEqual(code, 1)
        self.assertNotIn("made-up-secret", printed)

    def test_slow_slack_does_not_hold_up_the_job(self):
        """The nightly job must finish. If Slack does not answer within the
        time limit, the script gives up and reports that the message did
        not arrive."""
        with SlackStandIn(delay=3) as slack:
            self.write_address(slack.url)
            started = time.time()
            code, printed = self.run_main(extra=("--timeout", "1"))
            waited = time.time() - started
        self.assertEqual(code, 1)
        self.assertLess(waited, 2.5)

    def test_secret_address_is_never_printed(self):
        """Whatever the script prints goes into claude-archive.log. The
        failures are the cases where a script is tempted to print the
        address it could not reach."""
        url = closed_port_url()
        self.write_address(url)
        code, printed = self.run_main()
        self.assertNotIn("made-up-secret", printed)
        with SlackStandIn(status=404) as slack:
            self.write_address(slack.url)
            code, printed = self.run_main()
        self.assertNotIn("made-up-secret", printed)

    def test_empty_message_is_not_posted(self):
        """An empty post would show Jake a blank line in Slack and tell him
        nothing."""
        with SlackStandIn() as slack:
            self.write_address(slack.url)
            code, printed = self.run_main(message="  \n")
        self.assertEqual(code, 1)
        self.assertEqual(slack.shown(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
