#!/usr/bin/env python3
"""End-to-end tests for daily_archive.sh, the job launchd runs each morning.

The job does two things in order: archive_transcripts.py copies every
session in ~/.claude/projects into ~/Claude_Transcript_Archive, and
mine_transcripts.py rebuilds corpus.jsonl, the file that pairs each reply
with the next thing Jake typed. The point of having an archive at all is that
Claude Code deletes old sessions from ~/.claude/projects. So the one property
these tests protect is that a turn Jake typed stays in the corpus after
Claude Code has deleted the session it came from.

Until 2026-11-19 it did not. The job built the corpus from
~/.claude/projects, and on that day the corpus held no rows for August or
September 2026, although the archive held every session from both months.
Those months are the baseline for any comparison of Jake's stops across a
model change, and the months the first-reader persona was built from.

Each test runs the real script under a temporary HOME, so nothing in the
real archive, corpus, or log is touched.

Run: python3 test_daily_archive.py   (or via the repo-root Makefile: make test)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slack_stand_in import SlackStandIn, closed_port_url  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCRIPT = os.path.join(REPO, "scripts", "daily_archive.sh")


def session(home, project, name, typed, ts):
    """One live Claude Code session: a reply, then one turn Jake typed."""
    proj = os.path.join(home, ".claude", "projects", project)
    os.makedirs(proj, exist_ok=True)
    records = [
        {"type": "assistant", "timestamp": ts,
         "message": {"role": "assistant",
                     "content": [{"type": "text", "text": "a reply"}]}},
        {"type": "user", "timestamp": ts, "origin": {"kind": "human"},
         "message": {"role": "user", "content": typed}},
    ]
    with open(os.path.join(proj, name + ".jsonl"), "w") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")


def model_session(home, name, model, n, month):
    """One live session in which `model` writes n replies, each followed by
    a turn Jake typed. Every message is made up."""
    proj = os.path.join(home, ".claude", "projects", "proj")
    os.makedirs(proj, exist_ok=True)
    with open(os.path.join(proj, name + ".jsonl"), "w") as fh:
        for i in range(n):
            ts = "%s-%02dT%02d:%02d:00Z" % (month, 1 + i % 28, i % 24, i % 60)
            fh.write(json.dumps(
                {"type": "assistant", "timestamp": ts,
                 "message": {"role": "assistant", "model": model,
                             "content": [{"type": "text",
                                          "text": "reply %d" % i}]}}) + "\n")
            fh.write(json.dumps(
                {"type": "user", "timestamp": ts, "origin": {"kind": "human"},
                 "message": {"role": "user", "content": "ok %d" % i}}) + "\n")


def run_job(home, extra_env=None, check=True):
    # A test must never put a notification on Jake's real screen. Until
    # 2026-12-07 a test that made archiving fail ran the real
    # terminal-notifier, and a click on what it showed opened a note in a
    # temporary folder the test had already deleted. So every run gets a
    # notifier that does nothing unless the test passes its own.
    env = {"HOME": home, "PATH": os.environ["PATH"],
           "CLAUDE_ARCHIVE_NOTIFY": "/usr/bin/true"}
    env.update(extra_env or {})
    return subprocess.run(["bash", SCRIPT], env=env, check=check, timeout=60)


def corpus_turns(path):
    with open(path) as fh:
        return [json.loads(l)["human"] for l in fh]


class TestPrunedSessionsStayInTheCorpus(unittest.TestCase):

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.corpus = os.path.join(self.home, "Claude_Transcript_Archive",
                                   "corpus.jsonl")

    def tearDown(self):
        shutil.rmtree(self.home)

    def test_august_turn_survives_claude_code_deleting_its_session(self):
        """The bug of 2026-11-19, in miniature: an August session is archived,
        Claude Code deletes it, and a November session arrives. The corpus
        must hold both turns."""
        session(self.home, "proj", "aug", "I don't understand 'the bound'",
                "2026-08-20T10:00:00Z")
        run_job(self.home)
        os.remove(os.path.join(self.home, ".claude", "projects", "proj",
                               "aug.jsonl"))
        session(self.home, "proj", "nov", "too long",
                "2026-11-18T10:00:00Z")
        run_job(self.home)
        self.assertEqual(corpus_turns(self.corpus),
                         ["I don't understand 'the bound'", "too long"])

    def test_each_turn_appears_once_after_repeated_runs(self):
        """The job runs every day over an archive that keeps every session,
        so a turn must not be counted again on each run."""
        session(self.home, "proj", "aug", "what does 'the family' mean?",
                "2026-08-20T10:00:00Z")
        for _ in range(3):
            run_job(self.home)
        self.assertEqual(corpus_turns(self.corpus),
                         ["what does 'the family' mean?"])

    def test_every_turn_ever_typed_is_in_the_corpus_once(self):
        """The property the monthly check depends on, over several projects
        and months, with Claude Code deleting sessions between nightly runs:
        the corpus holds exactly the turns Jake typed, each once."""
        typed = []
        live = os.path.join(self.home, ".claude", "projects")
        plan = [  # (project, session, month) written before each night's run
            [("paper", "jun", "2026-06"), ("pkg", "aug1", "2026-08")],
            [("paper", "aug2", "2026-08"), ("course", "sep", "2026-09")],
            [("pkg", "oct", "2026-10")],
            [("paper", "nov", "2026-11"), ("course", "nov", "2026-11")],
        ]
        for night, sessions in enumerate(plan):
            for project, name, month in sessions:
                text = "what does '%s %s' mean?" % (project, name)
                session(self.home, project, name, text, month + "-15T10:00:00Z")
                typed.append(text)
            run_job(self.home)
            # Claude Code deletes the oldest sessions after the archive ran.
            if night == 1:
                os.remove(os.path.join(live, "paper", "jun.jsonl"))
                os.remove(os.path.join(live, "pkg", "aug1.jsonl"))
            if night == 2:
                os.remove(os.path.join(live, "course", "sep.jsonl"))
        self.assertEqual(sorted(corpus_turns(self.corpus)), sorted(typed))

    def test_job_fails_and_names_the_month_when_archiving_fails(self):
        """If the archive step cannot write, today's turn reaches neither the
        archive nor the corpus. The job must exit with an error, and its log
        must name the month that is short, so the loss is not silent."""
        blocked = os.path.join(self.home, "not_a_folder")
        open(blocked, "w").close()
        env = {"CLAUDE_TRANSCRIPT_ARCHIVE": blocked,
               "FIRST_READER_CORPUS": os.path.join(self.home, "corpus.jsonl")}
        session(self.home, "proj", "nov", "too long", "2026-11-18T10:00:00Z")
        result = run_job(self.home, env, check=False)
        self.assertNotEqual(result.returncode, 0)
        with open(os.path.join(self.home, "Library", "Logs",
                               "claude-archive.log")) as fh:
            self.assertIn("2026-11", fh.read())

    def notifier(self):
        """A stand-in for the Mac notification: a command that writes each
        argument it is given on its own line, so the test can read what Jake
        would have seen and what a click would open. The job runs
        $CLAUDE_ARCHIVE_NOTIFY with two arguments, the message and the note
        to open on a click, when it is set, and terminal-notifier otherwise."""
        seen = os.path.join(self.home, "notified.txt")
        cmd = os.path.join(self.home, "notify.sh")
        with open(cmd, "w") as fh:
            fh.write('#!/bin/bash\nprintf "%%s\\n" "$@" >> "%s"\n' % seen)
        os.chmod(cmd, 0o755)
        return cmd, seen

    def fail_archiving(self, extra_env=None):
        """Run the job with the archive step unable to write, after one
        session typed in November, so November comes up short."""
        blocked = os.path.join(self.home, "not_a_folder")
        open(blocked, "w").close()
        env = {"CLAUDE_TRANSCRIPT_ARCHIVE": blocked,
               "FIRST_READER_CORPUS": os.path.join(self.home, "corpus.jsonl")}
        env.update(extra_env or {})
        session(self.home, "proj", "nov", "too long", "2026-11-18T10:00:00Z")
        return run_job(self.home, env, check=False)

    def test_short_month_sends_a_notification_and_writes_the_check_file(self):
        """Jake chose on 2026-11-19 to hear about a short month by a Mac
        notification and in the today skill. The today skill reads
        corpus_check.txt, which sits beside the corpus."""
        cmd, seen = self.notifier()
        self.fail_archiving({"CLAUDE_ARCHIVE_NOTIFY": cmd})
        with open(seen) as fh:
            self.assertIn("2026-11", fh.read())
        with open(os.path.join(self.home, "corpus_check.txt")) as fh:
            self.assertIn("2026-11", fh.read())

    def test_clicking_the_notification_opens_a_note_that_says_what_to_do(self):
        """Jake, 2026-11-19: when he clicks a notification he wants to land
        where his next action is clear. So the job writes a note in his
        Obsidian vault naming the short month and the one thing to do, and
        the notification opens that note when clicked."""
        vault = os.path.join(self.home, "Documents", "Obsidian Vault")
        os.makedirs(vault)
        cmd, seen = self.notifier()
        self.fail_archiving({"CLAUDE_ARCHIVE_NOTIFY": cmd})
        note = os.path.join(vault, "transcript_corpus_check.md")
        with open(note) as fh:
            text = fh.read()
        self.assertIn("2026-11", text)
        # The next action: a Claude Code session in the repository that
        # holds the job, given the two files that say what went wrong.
        self.assertIn("cd ~/repos/ai_workflow", text)
        self.assertIn("corpus_check.txt", text)
        self.assertIn("claude-archive.log", text)
        with open(seen) as fh:
            self.assertEqual(fh.read().splitlines()[-1], note)

    def test_note_goes_beside_the_corpus_when_there_is_no_vault(self):
        """A collaborator's machine has no Obsidian vault at Jake's path."""
        cmd, seen = self.notifier()
        self.fail_archiving({"CLAUDE_ARCHIVE_NOTIFY": cmd})
        note = os.path.join(self.home, "transcript_corpus_check.md")
        self.assertTrue(os.path.exists(note))

    def test_no_notification_and_an_empty_check_file_when_nothing_is_short(self):
        cmd, seen = self.notifier()
        session(self.home, "proj", "aug", "I'm confused", "2026-08-20T10:00:00Z")
        run_job(self.home, {"CLAUDE_ARCHIVE_NOTIFY": cmd})
        self.assertFalse(os.path.exists(seen))
        with open(os.path.join(self.home, "Claude_Transcript_Archive",
                               "corpus_check.txt")) as fh:
            self.assertEqual(fh.read(), "")

    def test_note_is_removed_once_nothing_is_short(self):
        """A note left from a fixed problem would send Jake to fix it again."""
        vault = os.path.join(self.home, "Documents", "Obsidian Vault")
        os.makedirs(vault)
        note = os.path.join(vault, "transcript_corpus_check.md")
        with open(note, "w") as fh:
            fh.write("old warning\n")
        cmd, seen = self.notifier()
        session(self.home, "proj", "aug", "I'm confused", "2026-08-20T10:00:00Z")
        run_job(self.home, {"CLAUDE_ARCHIVE_NOTIFY": cmd})
        self.assertFalse(os.path.exists(note))

    def test_archive_moved_by_environment_variable_is_the_one_read(self):
        """archive_transcripts.py writes to $CLAUDE_TRANSCRIPT_ARCHIVE when it
        is set, so the corpus has to be built from that same place."""
        elsewhere = os.path.join(self.home, "elsewhere")
        env = {"CLAUDE_TRANSCRIPT_ARCHIVE": elsewhere,
               "FIRST_READER_CORPUS": os.path.join(elsewhere, "corpus.jsonl")}
        session(self.home, "proj", "aug", "I'm confused",
                "2026-08-20T10:00:00Z")
        run_job(self.home, env)
        os.remove(os.path.join(self.home, ".claude", "projects", "proj",
                               "aug.jsonl"))
        session(self.home, "proj", "nov", "too long", "2026-11-18T10:00:00Z")
        run_job(self.home, env)
        self.assertEqual(
            corpus_turns(os.path.join(elsewhere, "corpus.jsonl")),
            ["I'm confused", "too long"])


class TestNewModelNotice(unittest.TestCase):
    """Jake decided on 2026-12-07 that the nightly job should tell him when a
    new Claude model has written 435 replies with prose, the number the
    monthly report needs before it can compare the new model's stop share
    with the old model's. He does not want a desktop notification for this.
    So the job runs new_model_notice.py after rebuilding the corpus and adds
    what it prints to new_model_notice.txt beside the corpus, and the today
    skill shows that file the next time he asks what to work on. Every
    transcript here is made up."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.notice = os.path.join(self.home, "Claude_Transcript_Archive",
                                   "new_model_notice.txt")
        self.seen = os.path.join(self.home, "notified.txt")
        cmd = os.path.join(self.home, "notify.sh")
        with open(cmd, "w") as fh:
            fh.write('#!/bin/bash\nprintf "%%s\\n" "$@" >> "%s"\n' % self.seen)
        os.chmod(cmd, 0o755)
        self.env = {"CLAUDE_ARCHIVE_NOTIFY": cmd}

    def tearDown(self):
        shutil.rmtree(self.home)

    def notice_text(self):
        if not os.path.exists(self.notice):
            return ""
        with open(self.notice) as fh:
            return fh.read()

    def test_first_night_is_silent_and_a_later_new_model_is_written_down(self):
        """The first run records the models already in use and writes no
        notice. When a new model later reaches 435 replies, the notice file
        names it and gives the command that runs the report."""
        model_session(self.home, "old", "claude-opus-5", 435, "2026-08")
        run_job(self.home, self.env)
        self.assertEqual(self.notice_text(), "")
        model_session(self.home, "new", "claude-opus-6", 435, "2026-10")
        run_job(self.home, self.env)
        text = self.notice_text()
        self.assertIn("claude-opus-6", text)
        self.assertIn("scripts/monthly_check.py", text)

    def test_new_model_sends_no_desktop_notification(self):
        """Jake, 2026-12-07: "I don't like desktop notifications." """
        model_session(self.home, "old", "claude-opus-5", 435, "2026-08")
        run_job(self.home, self.env)
        model_session(self.home, "new", "claude-opus-6", 435, "2026-10")
        run_job(self.home, self.env)
        self.assertFalse(os.path.exists(self.seen))

    def test_a_model_is_written_down_on_one_night_only(self):
        """The notice stays in the file until Jake runs the report, so later
        nights must not add the same model again."""
        model_session(self.home, "old", "claude-opus-5", 435, "2026-08")
        run_job(self.home, self.env)
        model_session(self.home, "new", "claude-opus-6", 435, "2026-10")
        run_job(self.home, self.env)
        run_job(self.home, self.env)
        self.assertEqual(self.notice_text().count("claude-opus-6 has now"), 1)

    def test_model_short_of_435_replies_writes_nothing(self):
        model_session(self.home, "old", "claude-opus-5", 435, "2026-08")
        run_job(self.home, self.env)
        model_session(self.home, "new", "claude-opus-6", 434, "2026-10")
        run_job(self.home, self.env)
        self.assertEqual(self.notice_text(), "")


class TestMessagesGoToSlack(unittest.TestCase):
    """Jake, 2026-12-07: he dislikes desktop notifications, and he no longer
    asks the today skill what to work on every morning. He chose to get the
    nightly job's two messages in a Slack channel, which he opens when he
    wants to: the message that a new Claude model can be judged, and the
    warning that the corpus is missing turns for some month.

    The job posts to Slack when the file ~/.config/claude_archive/slack_webhook
    holds the address of a Slack incoming webhook. On a machine with no such
    file nothing changes, and the tests above cover that. When the file
    exists and Slack cannot be reached, the job falls back to the desktop
    notification, because a message that reaches Jake in a way he dislikes
    is better than a lost month of transcripts he never hears about.

    No test posts to Slack. Each uses a stand-in server on this machine, and
    every transcript is made up."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.seen = os.path.join(self.home, "notified.txt")
        cmd = os.path.join(self.home, "notify.sh")
        with open(cmd, "w") as fh:
            fh.write('#!/bin/bash\nprintf "%%s\\n" "$@" >> "%s"\n' % self.seen)
        os.chmod(cmd, 0o755)
        self.env = {"CLAUDE_ARCHIVE_NOTIFY": cmd}

    def tearDown(self):
        shutil.rmtree(self.home)

    def set_webhook(self, url):
        folder = os.path.join(self.home, ".config", "claude_archive")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "slack_webhook"), "w") as fh:
            fh.write(url + "\n")

    def desktop(self):
        """What the desktop notification would have shown, or "" if the job
        sent none."""
        if not os.path.exists(self.seen):
            return ""
        with open(self.seen) as fh:
            return fh.read()

    def new_model_arrives(self):
        """Two nights: the first records Opus 5 as in use, and on the second
        a made-up new model has 435 replies."""
        model_session(self.home, "old", "claude-opus-5", 435, "2026-08")
        run_job(self.home, self.env)
        model_session(self.home, "new", "claude-opus-6", 435, "2026-10")
        return run_job(self.home, self.env)

    def lose_november(self):
        """One night on which the archive step cannot write, so the corpus
        is short for November."""
        blocked = os.path.join(self.home, "not_a_folder")
        open(blocked, "w").close()
        env = dict(self.env, CLAUDE_TRANSCRIPT_ARCHIVE=blocked,
                   FIRST_READER_CORPUS=os.path.join(self.home, "corpus.jsonl"))
        session(self.home, "proj", "nov", "too long", "2026-11-18T10:00:00Z")
        return run_job(self.home, env, check=False)

    def test_new_model_message_is_posted_once_and_not_shown_on_the_desktop(self):
        with SlackStandIn() as slack:
            self.set_webhook(slack.url)
            self.new_model_arrives()
            run_job(self.home, self.env)  # a third night adds nothing
        self.assertEqual(len(slack.shown()), 1)
        self.assertIn("claude-opus-6", slack.shown()[0])
        self.assertIn("scripts/monthly_check.py", slack.shown()[0])
        self.assertEqual(self.desktop(), "")

    def test_today_skill_still_gets_both_messages_when_slack_has_them(self):
        """Slack is one more place to read the messages, not the only one.
        On a morning Jake does ask what to work on, the today skill reads
        new_model_notice.txt and corpus_check.txt beside the corpus, so the
        job must still write both."""
        with SlackStandIn() as slack:
            self.set_webhook(slack.url)
            self.new_model_arrives()
            with open(os.path.join(self.home, "Claude_Transcript_Archive",
                                   "new_model_notice.txt")) as fh:
                self.assertIn("claude-opus-6", fh.read())
            self.lose_november()
        with open(os.path.join(self.home, "corpus_check.txt")) as fh:
            self.assertIn("2026-11", fh.read())

    def test_short_month_is_posted_with_what_to_do_and_not_shown_on_the_desktop(self):
        """On the desktop, a click opened a note that said what to do. In
        Slack there is nothing to click, so the message itself must name the
        month and the one thing to do. The job still exits with an error."""
        with SlackStandIn() as slack:
            self.set_webhook(slack.url)
            result = self.lose_november()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(slack.shown()), 1)
        text = slack.shown()[0]
        self.assertIn("2026-11", text)
        self.assertIn("cd ~/repos/ai_workflow", text)
        self.assertIn("corpus_check.txt", text)
        self.assertIn("claude-archive.log", text)
        self.assertEqual(self.desktop(), "")

    def test_short_month_falls_back_to_the_desktop_when_slack_is_out_of_reach(self):
        self.set_webhook(closed_port_url())
        self.lose_november()
        self.assertIn("2026-11", self.desktop())

    def test_new_model_falls_back_to_the_desktop_when_slack_is_out_of_reach(self):
        """A click on the fallback notification must open something, which
        is what Jake found missing on 2026-12-07. It opens the file that
        holds the notice."""
        self.set_webhook(closed_port_url())
        self.new_model_arrives()
        self.assertIn("claude-opus-6", self.desktop())
        opened = self.desktop().splitlines()[-1]
        self.assertTrue(os.path.exists(opened), opened)
        with open(opened) as fh:
            self.assertIn("claude-opus-6", fh.read())

    def test_secret_address_stays_out_of_the_log(self):
        """The webhook address lets anyone post to Jake's channel, and the
        log is backed up off the machine."""
        self.set_webhook(closed_port_url())
        self.lose_november()
        with open(os.path.join(self.home, "Library", "Logs",
                               "claude-archive.log")) as fh:
            self.assertNotIn("made-up-secret", fh.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
