"""Tests for skills/today/scripts/today.py.

today.py answers one question at the start of a research morning: which
active project is closest to completion, and what is its next step. It reads
a short header at the top of each repository's HANDOFF.md and the date of the
repository's last commit, and prints a tab-separated table that the `today`
skill reads before offering Jake at most three options. The tests check the
decisions Jake made on 2026-10-25:

- Only a header line `active: no` removes a project. There is no time cutoff,
  because Jake returns to projects after a year or more.
- The table orders projects by the session's own estimate of sessions left,
  fewest first, so that his rule "work on whatever is closest to completion"
  can be applied by reading the top of the table. Ties go to the project with
  the most recent commit, because he will remember more of it.
- A deadline is optional. It shows as days remaining and does not change the
  order. A passed deadline shows as blank and its date does not appear at all,
  because an overdue count is what made Todoist and GitHub Issues into lists
  he stopped opening, and an agent shown the raw date would compute the count.
- A header written on an earlier day than the last commit is marked STALE.
  A header written the same day is current, because sessions usually write
  HANDOFF.md a minute before committing.
- An error is an error: a missing root directory exits nonzero instead of
  printing an empty table, which an agent would report as "no projects."

The test date is 2024-02-27, not the real date, so an implementation that
ignores --today and reads the clock fails. All dates are local calendar days
in a fixed time zone set below.

Stdlib only, offline, Python 3.9 or later, matching the other suites here.
"""

import csv
import datetime
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

# Fix the time zone for this process and every subprocess, so commit times,
# file times, and "days since" are computed in one zone whatever the machine's.
os.environ["TZ"] = "America/Chicago"
time.tzset()
# If the machine lacks the zone file, Python and git fall back to UTC without
# an error, and the late-night test would pass an implementation that counts
# in UTC. Stop instead.
assert time.strftime("%z", time.localtime(time.mktime((2024, 2, 27, 12, 0, 0, 0, 0, -1)))) == "-0600", \
    "America/Chicago time zone data is missing on this machine"

# The script is bundled with the `today` skill: skills/today/scripts/today.py.
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(SKILL_DIR, "scripts", "today.py")
TODAY = datetime.date(2024, 2, 27)
HEADER_ROW = "repo\tsessions_left\tdays_since_commit\tdeadline_in_days\tkind\tstale\tnext\twaiting_for"


def header(**fields):
    lines = ["---"] + [f"{k}: {v}" for k, v in fields.items()] + ["---", "", "# Handoff", "prose below the header"]
    return "\n".join(lines) + "\n"


def git_env(**extra):
    """An environment in which git ignores Jake's own configuration (commit
    signing, log.showSignature) and cannot be pointed at an outer repository
    by variables a git hook would set."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")
    env.update(extra)
    return env


class TodayTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def make_repo(self, name, handoff_text, commit_days_ago=1, commit_time=(12, 0),
                  handoff_days_ago=0, handoff_time=(13, 0), git=True, commit=True,
                  handoff_name="HANDOFF.md"):
        """A project directory. handoff_text=None means no handoff file;
        handoff_text may be bytes to write undecodable content. git=False
        means no repository; commit=False means a repository with no commits."""
        path = os.path.join(self.root, name)
        os.makedirs(path)
        if git:
            subprocess.run(["git", "init", "-q", path], check=True, env=git_env())
        if git and commit:
            with open(os.path.join(path, "README"), "w") as fh:
                fh.write(name + "\n")
            when = datetime.datetime.combine(TODAY - datetime.timedelta(days=commit_days_ago),
                                             datetime.time(*commit_time))
            # No offset in the date, so git reads it as local time in the zone above.
            env = git_env(GIT_AUTHOR_DATE=when.strftime("%Y-%m-%dT%H:%M:%S"),
                          GIT_COMMITTER_DATE=when.strftime("%Y-%m-%dT%H:%M:%S"))
            subprocess.run(["git", "-C", path, "add", "README"], check=True, env=env)
            subprocess.run(["git", "-C", path, "commit", "-q", "-m", "init"], check=True, env=env)
        if handoff_text is not None:
            hand = os.path.join(path, handoff_name)
            mode = "wb" if isinstance(handoff_text, bytes) else "w"
            with open(hand, mode) as fh:
                fh.write(handoff_text)
            # HANDOFF.md is untracked, so its age is its modification time.
            stamp = time.mktime(datetime.datetime.combine(
                TODAY - datetime.timedelta(days=handoff_days_ago), datetime.time(*handoff_time)).timetuple())
            os.utime(hand, (stamp, stamp))
        return path

    def run_raw(self, root=None, env=None, corpus_check=None, model_notice=None):
        # Every run names its corpus-check and new-model files, so no test
        # reads the real ones in Jake's home folder. By default neither exists.
        check = corpus_check or os.path.join(self.root, "no_corpus_check.txt")
        notice = model_notice or os.path.join(self.root, "no_new_model_notice.txt")
        return subprocess.run([sys.executable, SCRIPT, "--root", root or self.root, "--today", TODAY.isoformat(),
                               "--corpus-check", check, "--new-model-notice", notice],
                              capture_output=True, text=True, env=env or git_env())

    def run_today(self, env=None):
        out = self.run_raw(env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stderr, "")
        self.stdout = out.stdout
        # QUOTE_NONE: read the table exactly as an agent would see it.
        return list(csv.DictReader(io.StringIO(out.stdout), delimiter="\t", quoting=csv.QUOTE_NONE))

    def repos(self, rows):
        return [r["repo"] for r in rows]

    # --- the table itself

    def test_header_row_is_exact(self):
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        self.run_today()
        self.assertEqual(self.stdout.splitlines()[0], HEADER_ROW)

    def test_empty_root_prints_the_header_row_only(self):
        self.run_today()
        self.assertEqual(self.stdout.splitlines(), [HEADER_ROW])

    def test_missing_root_is_an_error_not_an_empty_table(self):
        missing = os.path.join(self.root, "no-such-dir")
        out = self.run_raw(root=missing)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("no-such-dir", out.stderr)
        self.assertNotIn("Traceback", out.stderr)

    # --- which projects appear

    def test_repo_with_header_appears_with_its_fields(self):
        self.make_repo("fastperm-paper", header(next="rerun the size simulation", kind="code",
                                                sessions_to_milestone=3, waiting_for="coauthor's data"))
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["fastperm-paper"])
        self.assertEqual(rows[0]["next"], "rerun the size simulation")
        self.assertEqual(rows[0]["sessions_left"], "3")
        self.assertEqual(rows[0]["kind"], "code")
        self.assertEqual(rows[0]["waiting_for"], "coauthor's data")

    # --- what a project is waiting for
    #
    # On 2026-11-24 Jake renamed the header line blocked_on to waiting_for and
    # decided that waiting is never a reason to leave a project out, because
    # there is always something he could do on it. The skill had been passing
    # over such projects. The skill's instructions are not run here, so these
    # tests hold the table to the rule.

    def test_waiting_changes_neither_the_list_nor_the_order(self):
        self.make_repo("waiting", header(next="x", sessions_to_milestone=1, waiting_for="a coauthor"))
        self.make_repo("free", header(next="y", sessions_to_milestone=2))
        self.assertEqual(self.repos(self.run_today()), ["waiting", "free"])

    def test_header_that_still_says_blocked_on_is_read_as_waiting_for(self):
        # Sessions wrote blocked_on in 49 headers before the rename. Each one
        # changes when a session next works there, and until then its text
        # must not vanish from the table.
        self.make_repo("older", header(next="x", sessions_to_milestone=1, blocked_on="the archive"))
        self.assertEqual(self.run_today()[0]["waiting_for"], "the archive")

    def test_waiting_for_is_used_when_a_header_has_both_lines(self):
        self.make_repo("both", header(next="x", sessions_to_milestone=1, blocked_on="old", waiting_for="new"))
        self.assertEqual(self.run_today()[0]["waiting_for"], "new")

    def test_empty_waiting_for_is_not_replaced_by_an_old_blocked_on(self):
        # Emptying waiting_for says the wait is over.
        self.make_repo("done", header(next="x", sessions_to_milestone=1, blocked_on="old", waiting_for=""))
        self.assertEqual(self.run_today()[0]["waiting_for"], "")

    def test_active_no_is_the_only_way_out(self):
        self.make_repo("old-paper", header(next="x", sessions_to_milestone=1, active="no"))
        self.make_repo("shouty", header(next="x", sessions_to_milestone=1, active="No"))
        self.make_repo("unsure", header(next="y", sessions_to_milestone=2, active="maybe"))
        self.make_repo("live-paper", header(next="z", sessions_to_milestone=3))
        self.assertEqual(self.repos(self.run_today()), ["unsure", "live-paper"])

    def test_repo_without_handoff_is_absent(self):
        self.make_repo("no-handoff", None)
        self.assertEqual(self.run_today(), [])

    def test_project_untouched_for_400_days_still_appears(self):
        # No time cutoff: Jake returns to work after a year.
        self.make_repo("sleeping", header(next="reread the draft", sessions_to_milestone=4),
                       commit_days_ago=400, handoff_days_ago=400)
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["sleeping"])
        self.assertEqual(rows[0]["days_since_commit"], "400")

    def test_handoff_in_another_case_is_found(self):
        # The Mac's file system ignores case and Linux's does not; the script
        # matches the name without regard to case so both behave the same.
        self.make_repo("lower", header(next="x", sessions_to_milestone=1), handoff_name="Handoff.md")
        self.assertEqual(self.repos(self.run_today()), ["lower"])

    # --- projects kept together inside a plain folder
    #
    # Jake keeps related projects together in folders such as ~/repos/EGAP and
    # ~/repos/CLASSES. Such a folder has neither .git nor its own HANDOFF.md.
    # He decided on 2026-11-24 that the script looks one level inside it. Every
    # other folder directly under the root is one project or none, so the
    # script still never crawls renv/, node_modules/, or nested checkouts.

    def test_project_inside_a_plain_folder_appears_under_both_names(self):
        # The row carries both names because two such folders could each hold
        # a project called "notes". The other columns come from the inner
        # project's own header and its own commits.
        self.make_repo("EGAP/methodsweb", header(next="check the Software page", kind="prose",
                                                 sessions_to_milestone=8),
                       commit_days_ago=29, handoff_days_ago=30)
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["EGAP/methodsweb"])
        self.assertEqual(rows[0]["next"], "check the Software page")
        self.assertEqual(rows[0]["sessions_left"], "8")
        self.assertEqual(rows[0]["days_since_commit"], "29")
        self.assertEqual(rows[0]["stale"], "STALE")

    def test_inner_projects_are_ordered_together_with_the_others(self):
        # Jake's rule is closest to completion first, wherever a project is kept.
        self.make_repo("paper", header(next="x", sessions_to_milestone=2))
        self.make_repo("CLASSES/textbook", header(next="x", sessions_to_milestone=1))
        self.make_repo("EGAP/guides", header(next="x", sessions_to_milestone=3))
        self.assertEqual(self.repos(self.run_today()), ["CLASSES/textbook", "paper", "EGAP/guides"])

    def test_same_project_name_in_two_plain_folders_gives_two_rows(self):
        self.make_repo("CLASSES/notes", header(next="a", sessions_to_milestone=1))
        self.make_repo("EGAP/notes", header(next="b", sessions_to_milestone=2))
        rows = self.run_today()
        self.assertEqual([(r["repo"], r["next"]) for r in rows], [("CLASSES/notes", "a"), ("EGAP/notes", "b")])

    def test_active_no_removes_an_inner_project_and_leaves_its_neighbors(self):
        self.make_repo("CLASSES/spring", header(next="x", sessions_to_milestone=1, active="no"))
        self.make_repo("CLASSES/fall", header(next="x", sessions_to_milestone=2))
        self.assertEqual(self.repos(self.run_today()), ["CLASSES/fall"])

    def test_handoff_inside_a_git_repository_is_ignored(self):
        # A repository is one project. A HANDOFF.md in a subfolder of it, such
        # as notes/HANDOFF.md, belongs to that project and is not a second one.
        self.make_repo("package", None)
        self.make_repo("package/notes", header(next="x", sessions_to_milestone=1), git=False)
        self.assertEqual(self.run_today(), [])

    def test_folder_with_its_own_handoff_is_one_project(self):
        # Writing HANDOFF.md in a plain folder says the folder is the project.
        self.make_repo("grants", header(next="outer", sessions_to_milestone=1), git=False)
        self.make_repo("grants/budget", header(next="inner", sessions_to_milestone=1))
        self.assertEqual(self.repos(self.run_today()), ["grants"])

    def test_active_no_in_a_folder_also_hides_the_projects_inside_it(self):
        # So one line from Jake takes a whole folder, such as Archive, off the list.
        self.make_repo("Archive", header(active="no"), git=False)
        self.make_repo("Archive/old-paper", header(next="x", sessions_to_milestone=1))
        self.assertEqual(self.run_today(), [])

    def test_handoff_three_levels_down_is_ignored(self):
        self.make_repo("EGAP/shelf/project", header(next="x", sessions_to_milestone=1))
        self.assertEqual(self.run_today(), [])

    def test_hidden_folder_inside_a_plain_folder_is_ignored(self):
        self.make_repo("EGAP/.guide-work", header(next="x", sessions_to_milestone=1), git=False)
        self.assertEqual(self.run_today(), [])

    def test_unreadable_plain_folder_does_not_stop_the_run(self):
        # One folder the script may not list must not cost Jake the whole table.
        # A user with full rights, such as root, can list it anyway, so the
        # folder is empty and the result is the same either way.
        self.make_repo("live-paper", header(next="x", sessions_to_milestone=1))
        locked = os.path.join(self.root, "locked")
        os.makedirs(locked)
        os.chmod(locked, 0)
        try:
            self.assertEqual(self.repos(self.run_today()), ["live-paper"])
        finally:
            os.chmod(locked, 0o700)

    def test_folder_without_git_appears_with_unknown_age(self):
        # The root itself is a repository with a commit, so an implementation
        # that runs `git -C folder log` would report the root's commit instead.
        subprocess.run(["git", "init", "-q", self.root], check=True, env=git_env())
        open(os.path.join(self.root, "root-file"), "w").close()
        subprocess.run(["git", "-C", self.root, "add", "root-file"], check=True, env=git_env())
        subprocess.run(["git", "-C", self.root, "commit", "-q", "-m", "outer"], check=True, env=git_env())
        self.make_repo("notes-only", header(next="x", sessions_to_milestone=2), git=False)
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["notes-only"])
        self.assertEqual(rows[0]["days_since_commit"], "?")

    def test_repo_with_no_commits_appears_with_unknown_age(self):
        self.make_repo("brand-new", header(next="x", sessions_to_milestone=2), commit=False)
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["brand-new"])
        self.assertEqual(rows[0]["days_since_commit"], "?")

    # --- headers that are missing or broken

    def test_handoff_without_header_shows_question_marks_and_sorts_last(self):
        # The first run shows which active projects still need a header.
        self.make_repo("needs-header", "# Handoff\n\nprose only\n")
        self.make_repo("has-header", header(next="y", kind="math", sessions_to_milestone=9))
        rows = self.run_today()
        self.assertEqual(self.repos(rows), ["has-header", "needs-header"])
        for field in ("sessions_left", "next", "kind"):
            self.assertEqual(rows[1][field], "?")

    def test_header_without_closing_line_counts_as_no_header(self):
        self.make_repo("unclosed", "---\nnext: x\nsessions_to_milestone: 1\n\n# Handoff\n")
        self.assertEqual(self.run_today()[0]["sessions_left"], "?")

    def test_line_without_colon_does_not_stop_the_run(self):
        self.make_repo("broken", "---\nthis line has no colon\nnext: fix it\nsessions_to_milestone: 2\n---\n")
        self.make_repo("fine", header(next="y", sessions_to_milestone=3))
        rows = {r["repo"]: r for r in self.run_today()}
        self.assertEqual(sorted(rows), ["broken", "fine"])
        self.assertEqual(rows["broken"]["next"], "fix it")

    def test_undecodable_handoff_does_not_stop_the_run(self):
        self.make_repo("latin1", b"---\nnext: caf\xe9\nsessions_to_milestone: 2\n---\n")
        self.make_repo("fine", header(next="y", sessions_to_milestone=3))
        self.assertEqual(sorted(self.repos(self.run_today())), ["fine", "latin1"])

    # --- parsing values

    def test_colon_inside_a_value_is_kept(self):
        self.make_repo("p", header(next="fix: the 10:30 bug", sessions_to_milestone=1))
        self.assertEqual(self.run_today()[0]["next"], "fix: the 10:30 bug")

    def test_quote_characters_inside_a_value_print_unchanged(self):
        self.make_repo("p", header(next='read "Smith 2020" first', sessions_to_milestone=1))
        self.assertEqual(self.run_today()[0]["next"], 'read "Smith 2020" first')

    def test_quotes_around_a_value_are_removed(self):
        self.make_repo("p", '---\nnext: "rerun it"\nsessions_to_milestone: \'2\'\n---\n')
        row = self.run_today()[0]
        self.assertEqual(row["next"], "rerun it")
        self.assertEqual(row["sessions_left"], "2")

    # --- order

    def test_fewest_sessions_first_as_numbers(self):
        # 10 and 2 catch an implementation that sorts the text "10" before "2".
        self.make_repo("ten", header(next="a", sessions_to_milestone=10))
        self.make_repo("unknown", header(next="b"))
        self.make_repo("two", header(next="c", sessions_to_milestone=2))
        self.make_repo("one", header(next="d", sessions_to_milestone=1))
        self.assertEqual(self.repos(self.run_today()), ["one", "two", "ten", "unknown"])

    def test_ties_go_to_the_most_recent_commit(self):
        # Names chosen so that alphabetical order would give the wrong answer.
        self.make_repo("aaa-older", header(next="a", sessions_to_milestone=2), commit_days_ago=30)
        self.make_repo("zzz-recent", header(next="b", sessions_to_milestone=2), commit_days_ago=3)
        self.assertEqual(self.repos(self.run_today()), ["zzz-recent", "aaa-older"])

    def test_last_tie_break_is_the_repo_name(self):
        # Equal sessions and no commit dates: without a final key the order
        # would follow the file system's listing, which differs by machine.
        self.make_repo("bbb", header(next="a", sessions_to_milestone=2), git=False)
        self.make_repo("aaa", header(next="b", sessions_to_milestone=2), git=False)
        self.assertEqual(self.repos(self.run_today()), ["aaa", "bbb"])

    def test_deadline_does_not_change_the_order(self):
        self.make_repo("far-from-done", header(next="a", sessions_to_milestone=6, deadline="2024-03-01"))
        self.make_repo("nearly-done", header(next="b", sessions_to_milestone=1))
        self.assertEqual(self.repos(self.run_today()), ["nearly-done", "far-from-done"])

    # --- deadlines

    def test_deadline_shows_days_remaining_across_a_leap_day(self):
        # 2024-02-27 to 2024-03-12: two days to reach 29 February, then twelve in March.
        self.make_repo("grant", header(next="a", sessions_to_milestone=2, deadline="2024-03-12"))
        self.assertEqual(self.run_today()[0]["deadline_in_days"], "14")

    def test_deadline_today_shows_zero(self):
        self.make_repo("due", header(next="a", sessions_to_milestone=2, deadline="2024-02-27"))
        self.assertEqual(self.run_today()[0]["deadline_in_days"], "0")

    def test_passed_deadline_is_blank_and_its_date_never_appears(self):
        self.make_repo("late", header(next="a", sessions_to_milestone=2, deadline="2024-02-01"))
        row = self.run_today()[0]
        self.assertEqual(row["deadline_in_days"], "")
        self.assertNotIn("2024-02-01", self.stdout)
        self.assertNotIn("overdue", self.stdout.lower())

    def test_malformed_deadline_is_blank_and_does_not_stop_the_run(self):
        self.make_repo("vague", header(next="a", sessions_to_milestone=2, deadline="soon"))
        self.assertEqual(self.run_today()[0]["deadline_in_days"], "")

    def test_no_deadline_is_blank(self):
        self.make_repo("open", header(next="a", sessions_to_milestone=2))
        self.assertEqual(self.run_today()[0]["deadline_in_days"], "")

    # --- staleness and days since the last commit

    def test_header_from_an_earlier_day_than_the_last_commit_is_stale(self):
        self.make_repo("worked-since", header(next="a", sessions_to_milestone=2),
                       commit_days_ago=2, handoff_days_ago=10)
        self.make_repo("up-to-date", header(next="b", sessions_to_milestone=3),
                       commit_days_ago=10, handoff_days_ago=2)
        rows = {r["repo"]: r for r in self.run_today()}
        self.assertEqual(rows["worked-since"]["stale"], "STALE")
        self.assertEqual(rows["up-to-date"]["stale"], "")

    def test_header_written_minutes_before_a_same_day_commit_is_current(self):
        self.make_repo("normal-session", header(next="a", sessions_to_milestone=2),
                       commit_days_ago=1, commit_time=(12, 0),
                       handoff_days_ago=1, handoff_time=(11, 55))
        self.assertEqual(self.run_today()[0]["stale"], "")

    def test_jakes_git_settings_do_not_change_the_dates(self):
        # A global setting that changes how `git log` prints dates or adds
        # signature lines must not change what the script reads.
        cfg = os.path.join(tempfile.mkdtemp(), "gitconfig")
        self.addCleanup(shutil.rmtree, os.path.dirname(cfg), True)
        with open(cfg, "w") as fh:
            fh.write("[log]\n\tdate = relative\n\tshowSignature = true\n")
        self.make_repo("p", header(next="a", sessions_to_milestone=2), commit_days_ago=1)
        self.assertEqual(self.run_today(env=git_env(GIT_CONFIG_GLOBAL=cfg))[0]["days_since_commit"], "1")

    def test_days_since_commit_counts_local_calendar_days(self):
        # 23:30 on 26 February in Chicago is 05:30 on 27 February in UTC, so
        # an implementation that counts in UTC reports 0 instead of 1.
        self.make_repo("late-night", header(next="a", sessions_to_milestone=2),
                       commit_days_ago=1, commit_time=(23, 30))
        self.assertEqual(self.run_today()[0]["days_since_commit"], "1")


    # --- the warning when the corpus has lost turns
    #
    # The nightly job (scripts/daily_archive.sh) counts Jake's turns per month
    # in the corpus, the archive, and Claude Code's own folder, and writes one
    # line per month that comes up short to corpus_check.txt beside the
    # corpus, or an empty file when nothing is short. Jake chose on 2026-11-19
    # to hear about a short month in two places: a Mac notification from the
    # job, and here, the next time he asks what to work on. The warning goes
    # to stderr so the table an agent reads stays exactly as it was.

    def write_check(self, text):
        path = os.path.join(self.root, "corpus_check.txt")
        with open(path, "w") as fh:
            fh.write(text)
        return path

    def test_short_month_is_named_in_a_warning_and_the_table_is_unchanged(self):
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        check = self.write_check("2026-08 archive 114 0\n")
        out = self.run_raw(corpus_check=check)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("2026-08", out.stderr)
        self.assertEqual(out.stdout.splitlines()[0], HEADER_ROW)
        self.assertEqual(out.stdout.splitlines()[1].split("\t")[0], "p")

    def test_empty_check_file_gives_no_warning(self):
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        out = self.run_raw(corpus_check=self.write_check(""))
        self.assertEqual(out.stderr, "")

    # --- the notice that a new Claude model can be judged
    #
    # On 2026-12-07 Jake asked to hear here, and not by a desktop
    # notification, when a new Claude model has written the 435 replies the
    # monthly report needs. The nightly job writes new_model_notice.txt beside
    # the corpus, and running the report deletes it. The notice goes to stderr
    # with the corpus warning, so the table an agent reads is unchanged.

    def test_new_model_notice_is_shown_word_for_word_and_the_table_is_unchanged(self):
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        path = os.path.join(self.root, "new_model_notice.txt")
        text = ("claude-opus-6 has now written 435 of your replies. To run the report:\n"
                "    cd ~/repos/ai_workflow && python3 scripts/monthly_check.py --corpus c.jsonl\n")
        with open(path, "w") as fh:
            fh.write(text)
        out = self.run_raw(model_notice=path)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("claude-opus-6 has now written 435 of your replies.", out.stderr)
        self.assertIn("python3 scripts/monthly_check.py --corpus c.jsonl", out.stderr)
        self.assertEqual(out.stdout.splitlines()[1].split("\t")[0], "p")

    def test_no_notice_file_gives_no_notice(self):
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        self.assertEqual(self.run_raw().stderr, "")

    def test_missing_check_file_gives_no_warning(self):
        """A machine without the archive job, such as a collaborator's, has
        no check file, and today.py must not complain about it there."""
        self.make_repo("p", header(next="x", sessions_to_milestone=1))
        self.assertEqual(self.run_raw().stderr, "")


if __name__ == "__main__":
    unittest.main()
